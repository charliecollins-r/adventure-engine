"""Morgue: The carcass hook (the line's second half), the drawers, the ring.

Part of The Harvest's first floor, declared here and written into adventure.json by scripts/build_first_floor.py
(`python3 scripts/make.py first_floor`). Edit this file, never adventure.json's copy: the next build puts this back.
Helpers are tools/advkit's: obj() an object (hotspot box top-left x, y, w, h; a sprite's x, y is its feet), I() an
interaction, M() a line, F/NF a flag is/isn't set, HAS an item held, SF set a flag, SCORE points once, H() a hint (its
nudge comes on the first ask), light() an ambient light. Interactions are first-match: the specific ones come first.
Hints are last-match: the general ones come first.
"""
from ._kit import *

# Perspective: he grows toward the camera (round 12: drawn flat at 0.35 he was a child beside Okafor's slab). The
# hook-climb poses are drawn at his size where he stands for it (the hook's walk_to, y 612), so nothing jumps.
MORGUE_DEPTH = {"far_y": 419, "far": 0.95, "near_y": 719, "near": 1.65}   # round 13: the slab at his waist
HOOK_K = MORGUE_DEPTH["far"] + (MORGUE_DEPTH["near"] - MORGUE_DEPTH["far"]) * (612 - MORGUE_DEPTH["far_y"]) / (MORGUE_DEPTH["near_y"] - MORGUE_DEPTH["far_y"])


# ── the view act1_morgue ────────────────────────────────────────────────────────────────────────────────────────────────
MORGUE_LIGHTS = {
    "lights": [
        light(0.5, 0.1, 0.35, [80, 120, 180], 0.2, 0.15, 0.22, 0),
        light(0.55, 0.25, 0.2, [50, 180, 100], 0.45, 0.3, 0.25, 1),
        light(0.15, 0.4, 0.18, [180, 140, 50], 0.3, 0.2, 0.15, 2),
    ],
}

act1_morgue = {
    "id": "act1_morgue",
    "name": "Morgue",
    "objects": [
        "idle_morgue_tube_left",
        "idle_morgue_tube_right",
        "morgue_drawers",
        "autopsy_slab",
        "recycling_vats",
        "morgue_chemical_cabinet",
        "morgue_drain_channel",
        "human_body",
        "okafor_eyes_closed",
        "morgue_carcass_hook",
        "pilot_hook_step",
        "pilot_hook_grip",
        "pilot_hook_reach",
        "pilot_hook_holding",
        "nav_act1_morgue_to_act1_feeding_station",
        "alarm_hunter_morgue",
    ],
    "background_key": "act1_morgue",
    "background_file": "backgrounds/act1_morgue.webp",
    "sprite_filter": "brightness(0.82) saturate(0.7)",   # the hero and the pixel sprites lit like the room (cut-outs: LIT_BY_ITSELF); saturate 0.7: at 0.8 he read warm in the cool room (sprite-light lint)
    # the painted rail stands in front of the carcass hook's ring: the painting's own rail pixels are drawn again over
    # anything hung behind it (outline traced from the rail's warm pixels around the ring; the hero never goes behind)
    "foreground": [{
        "polygon": [[353.7, 163.1], [356.5, 162.2], [359.3, 160.3], [362.1, 161.2], [364.9, 162.2], [367.7, 164.1],
                    [370.5, 166.9], [371.9, 166.9], [372.6, 178.1], [371.2, 178.1], [368.4, 178.1], [365.6, 177.2],
                    [362.8, 177.2], [360.0, 176.2], [357.2, 176.2], [354.4, 176.2]],
        "baseline": 300,
    }],
    "hints": [
        H("Nobody searches a morgue, so there may be something useful left in this one.",
          nudge="Nobody wants to search a morgue. Which is why there might be something left in it.", nudge_voice=VO("mo_nudge_search")),
        H("I've found what's useful here.", when=[ANY(F("carcass_hook_taken"), F("gap_crossed"))]),
        H("The barbed carcass hook on the rail over the drawers is made to catch and hold, handy for a gap.", when=[NF("carcass_hook_taken"), NF("gap_crossed")],
          nudge="Things here hang from that rail on something that bites. Something that bites would catch a railing.", nudge_voice=VO("mo_nudge_bites")),
    ],
    "character": {"x": 726, "y": 604, "facing": "right", "sprite_set": "idle"},
    "ambient_lighting": MORGUE_LIGHTS,
    "ambient_audio": "audio/ambient_morgue.mp3",
    "walk_area": {**FLOOR("act1_morgue"),   # traced from its floor mask (scripts/build_floor_masks.py)
                  "depth_scale": MORGUE_DEPTH},   # he grows toward the camera (round 12: drawn flat at 0.35 he was a child beside the furniture)
    "lighting_variants": deck_lighting(MORGUE_LIGHTS, alarm=False),
    # a cold mist curling up off the drainage channel, and the vats' warm breath above them (behind him)
    "particles": [
        {"kind": "drift", "region": [[478, 560], [584, 560], [596, 720], [466, 720]], "count": 8, "angle": -90,
         "spread": 20, "speed": 6, "sway": 6, "size": [3, 6], "period": [6, 10], "color": [170, 235, 205], "opacity": 0.13},
        {"kind": "drift", "region": [[532, 120], [742, 120], [742, 250], [532, 250]], "count": 7, "angle": -90,
         "spread": 25, "speed": 5, "sway": 5, "size": [3, 5], "period": [7, 12], "color": [190, 240, 215], "opacity": 0.11},
    ],
}

# ── objects (their ids are listed in the views above, in that order) ────────────────────────────────────────────────────

morgue_drawers = obj("morgue_drawers", "Specimen Drawers",
    "Walls of drawers holding failed specimens. Most are sealed. One is partly open.",
    187, 153, 139, 176, walk_to=(492, 613, "left"), color="#2a2a2a", label="Drawers", hiding_spot=True,
    interactions=[
        I("look", M("Drawers floor to ceiling, each big enough for a body. Most are sealed and frosted. One hangs open, and I'm trying not to look at who's in it.", voice=VO("mo_drawers_look"))),
        I("hand", M("The sealed ones are cold. Through one frosted window, something scaled and grey-green, built much like me. Different species. Same drawer.")),
        I("talk", M("\"How many have they processed?\" The drawers just go on and on.")),
        I("move", M("The drawers are part of the wall, every one of them full or waiting.")),
        I("use_item", M("I tilt the shard to catch the light through one frosted window: scales, grey-green, eyes shut. I wish I hadn't looked."), item="pod_glass_shard"),
    ])

autopsy_slab = obj("autopsy_slab", "Autopsy Slab",
    "A central examination slab with drainage channels and overhead lights.",
    475, 336, 187, 118, color="#3a3a3a", label="Slab",
    interactions=[
        I("look", M("A dissection slab, draining to the recycling vats, its lights aimed at a torso that isn't there. Freshly hosed down, the drain still wet. They clean up after every one.")),
        I("hand", M("A thin film coats the slab. I wipe my fingers on my suit and think about something else.")),
        I("talk", M("\"I don't want to know what happened here.\" The drainage grooves tell me anyway.")),
        I("move", M("The slab is cabled to the floor. I'm not getting any closer than I have to.")),
        I("use_item", M("Somebody's already done enough cutting on that slab. I'm not adding to it."), item="surgical_probe"),
    ])

recycling_vats = obj("recycling_vats", "Recycling Vats",
    "Large vats where failed specimens are dissolved and reclaimed.",
    519, 89, 230, 248, color="#2a3a1a", label="Vats",
    interactions=[
        I("look", M("Three vats of bubbling green. Failed specimens become hull, gardens and instruments. Nothing is wasted, and nobody leaves.")),
        I("hand", M("The heat off the rim warns me away. I listen to it.")),
        I("talk", M("The vats gurgle, almost like a stomach. They really don't waste anything.")),
        I("move", M("Each vat is sunk into the floor to its rim. No lip to grip, and I don't want one.")),
        I("use_item", M("I'm not bottling what's left of somebody. They've been in enough jars."), item="empty_sample_jar"),
    ])

morgue_chemical_cabinet = obj("morgue_chemical_cabinet", "Chemical Storage Cabinet",
    "A wall cabinet with bio-organic seals and alien hazard symbols.",
    482, 182, 38, 150, walk_to=(500, 613, "right"), state="sealed", color="#2a3a2a", label="Cabinet",
    interactions=[
        I("look", M("A cabinet sealed with bio-locks. The triangle-and-circle hazard marks read the same in Choir notation. Some warnings don't need a translator.")),
        I("hand", M("Bio-locks, shaped for broad Choir hands, not fingers. The cabinet can keep its secrets.")),
        I("talk", M("I keep my voice down. Choir locks answer to hands, not words.")),
        I("use_item", M("The cabinet wants a palm, not a card. A much bigger palm."), item="containment_key_card"),
        I("use_item", M("I work the tip into the bio-lock. It clenches around the scalpel like a fist, and I only just get the blade back."), item="surgical_probe"),
    ], look_range=120)

morgue_drain_channel = obj("morgue_drain_channel", "Drainage Channel",
    "A wide floor channel catching runoff from the vats and the slab.",
    428, 548, 134, 167, color="#1a2a1a", label="Drain",
    interactions=[
        I("look", M("A green channel of runoff flows back into the ship's recycling. Small things glint in the murk. I decide they're pebbles.")),
        I("hand", M("Warm, thick, and the hard thing I find is a bit of bone. I drop it back in and don't count the others.")),
        I("talk", M("The channel gurgles as it drains. It sounds uncomfortably like digestion.")),
        I("use_item", M("It's mostly runoff from the vats. I'll find something cleaner to bottle."), item="empty_sample_jar"),
    ], look_range=160)

human_body = obj("human_body", "Open Drawer",
    "A drawer pulled open at floor level, right in front of me. Somebody is lying in it.",
    150, 495, 262, 225, visual={"color": "#2a2a3a", "label": "Open Drawer", "animation": "glimmer"},
    interactions=[
        I("look", [
            M("A human, like me, not long dead. His eyes are open; neat surgical marks cross his chest. I wasn't the first specimen to wake up.", voice=VO("mo_body_look")),
            SOUND("discovery"),
            SF("body_seen"),
            SCORE("body_seen", 1),
        ], when=[NF("body_seen")]),
        I("look", M("Okafor. The name in the lab wall. Day three was as far as he got. His left hand is still curled shut around something.", voice=VO("okafor_morgue_hand")), when=[F("body_seen"), F("scrawl_read"), NF("ring_taken")]),
        I("look", M("Okafor. The name in the lab wall. Day three was as far as he got. I'll get further. For both of us.", voice=VO("okafor_morgue_further")), when=[F("body_seen"), F("scrawl_read")]),
        I("look", M("The dead man lies still. The marks on his chest are neat and unhurried, which is the worst part. His left hand is curled shut around something."), when=[F("body_seen"), NF("ring_taken")]),
        I("look", M("The dead man lies still. The marks on his chest are neat and unhurried, which is the worst part. It won't happen to me."), when=[F("body_seen")]),
        I("hand", [
            M("A human, like me. I close his eyes. Cold but not stiff: not dead long. I wasn't the first to wake up, and the first didn't make it.", voice=VO("mo_body_hand")),
            SOUND("discovery"),
            SF("body_seen"),
            SF("okafor_eyes_closed"),
            SCORE("body_seen", 1),
        ], when=[NF("body_seen")]),
        I("hand", [
            M("His left hand is curled shut. I open it gently: a plain gold ring. I take it. Someone should carry it home.", voice=VO("mo_ring_take")),
            ADD("wedding_ring"),
            SF("ring_taken"),
            SCORE("ring_taken", 2),
        ], when=[F("body_seen"), NF("ring_taken")]),
        # a player who looked first (his eyes open in that line) and took the ring hasn't closed them yet
        I("hand", [M("I close his eyes. It's the least I can do, and right now the most."), SF("okafor_eyes_closed")],
          when=[NF("okafor_eyes_closed")]),
        I("hand", M("I've closed his eyes. All that's left to do for him is get out and tell someone."), when=[F("body_seen")]),
        I("talk", M("\"I'll tell someone you were here.\" It's the one promise on this ship I can keep.")),
    ], look_range=175)

# his eyes shut once the pilot has closed them: the owner's edit cut to the eyes (build_okafor_eyes.py), drawn over
# the painting in its own pixels; no hotspot of its own (the drawer under it answers)
_EYES = sidecar("okafor_eyes_closed.json")
okafor_eyes_closed = prop("okafor_eyes_closed", "Okafor's Closed Eyes", _EYES["x"], _EYES["y"],
    sprite_file("sprites/okafor_eyes_closed.png", scale=PAINTED, filter=LIT_BY_ITSELF, pass_through=True),
    visible_when=[F("okafor_eyes_closed")])

morgue_carcass_hook = obj("morgue_carcass_hook", "Carcass Hook",
    "A barbed bio-metal hook hanging from a rail over the drawers.",
    # drawn at the size it is in his hand (frame 2 of his hook climb): its ring on the rail as before (sprite left
    # and top kept), 21 x 37 (was 33 x 60, two-thirds of his height)
    366, 214, 21, 37, walk_to=(466, 612, "left"), visual={"color": "#5a5a4a", "label": "Hook", "animation": "glimmer"},
    sprite=sprite_file("sprites/carcass_hook.png", scale=0.05, filter="saturate(0.6) hue-rotate(-12deg) brightness(0.9)"),
    interactions=[
        I("look", M("A heavy carcass hook on a rail over the drawers, for dragging bodies out. Barbed, and nasty with it.", voice=VO("mo_hook_look"))),
        I("hand", [
            # he climbs the drawer fronts to it, works it off the rail, climbs down with it (HOOK_CLIMB below)
            # his line starts as the hook leaves the rail (round 12: it used to play while he was still on the floor)
            play_pose(steps=[("pilot_hook_step", 0.5), ("pilot_hook_grip", 0.5), ("pilot_hook_reach", 1.6)], then=[
                M("I work the hook free with a wet creak. Heavy, curved like a talon, with a thick eyelet at the top. It's been in better men than me. One of them is right there in the drawer. Sorry, friend.", voice=VO("mo_hook_take")),
                HIDE("morgue_carcass_hook"),
                play_pose(steps=[("pilot_hook_grip", 0.4), ("pilot_hook_step", 0.4), ("pilot_hook_holding", 1.2)], then=[
                    ADD("carcass_hook"),
                    SF("carcass_hook_taken"),
                    SCORE("carcass_hook_taken", 1),
                ]),
            ]),
        ], when=[NF("carcass_hook_taken")]),
        I("talk", M("I eye the hook and its rail. \"Not me,\" I mutter. \"Not today.\"")),
        I("move", M("It's hung fast on its rail. I'd have to work it free by hand.")),
    ], look_range=160)

# The hook climb: the owner's three-frame sheet (scripts/build_pilot_poses.py, his walk sheet's cells and scale), one
# frame per pose object (sprite.sequence). The rail is three of his heights up the drawer wall, so he climbs it: a boot
# on the body drawer's back rim, then up the drawer fronts by their handles, hands on the hook's shank at the top
# (frame 1's hands are 102 units above its feet and 19 left of its middle), then down again and on the floor with it.
def _hook_pose(id, frame, x, y):
    return prop(id, "The pilot", x, y, sprite_file("sprites/character_hook_climb.png", columns=3, frame_rate=1,
                scale=round(0.35 * HOOK_K, 4), sequence=[frame], pass_through=True, filter=HOOK_CLIMB_LIGHT), visible=False,
                desc="The pilot, climbing to the hook.")

# the sheet came warmer than his walk sheet: the room's own filter with less colour, so he reads cool like his walk
HOOK_CLIMB_LIGHT = "brightness(0.8) saturate(0.5) sepia(0.18) hue-rotate(130deg)"   # and a touch of the drawer wall's teal (round 12)

pilot_hook_step = _hook_pose("pilot_hook_step", 0, 404, 505)      # a boot up on the body drawer's back rim
pilot_hook_grip = _hook_pose("pilot_hook_grip", 0, 394, 405)      # up the drawer fronts, hands on a handle above
pilot_hook_reach = _hook_pose("pilot_hook_reach", 1, round(385 + 19 * (HOOK_K - 1), 1), round(297 + 102 * (HOOK_K - 1), 1))    # stretched up, hands on the hook under the rail
pilot_hook_holding = _hook_pose("pilot_hook_holding", 2, 466, 612)  # back on the floor where he stood, the hook in hand

nav_act1_morgue_to_act1_feeding_station = obj("nav_act1_morgue_to_act1_feeding_station", "Back to Feeding Station",
    "A passage leading back to the Feeding Station.",
    563, 633, 359, 87, color="rgba(70, 130, 180, 0.25)", label="Back",
    interactions=[
        I("look", M("Back to the Feeding Station. I can hear the energy barriers humming.")),
        I("move", [
            VIEW("act1_feeding_station", at={"x": 139, "y": 642, "facing": "right"}),
            SF("feeding_station_visited"),
            M("I head back to the Feeding Station."),
        ]),
        I("hand", M("The membrane gives under my hand, then draws back to let me through.")),
        I("talk", M("A mechanical hum from the next chamber: the nutrient pumps, still feeding the cages.")),
    ])

alarm_hunter_morgue = obj("alarm_hunter_morgue", "Hunter Drone",
    "A hunter drone, answering the alarm.",
    780, 560, 80, 120, visible=False, color="rgba(200, 60, 60, 0.2)", label="Hunter drone", walk_to=False,
    shadow={"width": 46, "height": 10, "opacity": 0.42, "offset_y": 18, "color": "rgba(34,4,4,0.95)"},
    sprite=sprite_file("sprites/hunter_drone.png", columns=4, frame_rate=4, scale=0.25),
    interactions=[
        I("look", M("It drifts over the slab, reading the dead one by one, looking for the one that's still warm.")),
    ])

VIEWS = [act1_morgue]
OBJECTS = [
    IDLE("morgue_tube_left", "Ceiling tube"),
    IDLE("morgue_tube_right", "Ceiling tube"),
    morgue_drawers,
    autopsy_slab,
    recycling_vats,
    morgue_chemical_cabinet,
    morgue_drain_channel,
    human_body,
    okafor_eyes_closed,
    morgue_carcass_hook,
    pilot_hook_step,
    pilot_hook_grip,
    pilot_hook_reach,
    pilot_hook_holding,
    nav_act1_morgue_to_act1_feeding_station,
    alarm_hunter_morgue,
]
