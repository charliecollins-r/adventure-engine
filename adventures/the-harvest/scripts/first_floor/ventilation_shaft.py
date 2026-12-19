"""Ventilation Shaft: Where the first floor ends: the drop into the shaft (the vent maze takes over from here).

Part of The Harvest's first floor, declared here and written into adventure.json by scripts/build_first_floor.py
(`python3 scripts/make.py first_floor`). Edit this file, never adventure.json's copy: the next build puts this back.
Helpers are tools/advkit's: obj() an object (hotspot box top-left x, y, w, h; a sprite's x, y is its feet), I() an
interaction, M() a line, F/NF a flag is/isn't set, HAS an item held, SF set a flag, SCORE points once, H() a hint (its
nudge comes on the first ask), light() an ambient light. Interactions are first-match: the specific ones come first.
Hints are last-match: the general ones come first.
"""
from ._kit import *

# ── the view act1_ventilation_shaft ─────────────────────────────────────────────────────────────────────────────────────
act1_ventilation_shaft = {
    "id": "act1_ventilation_shaft",
    "name": "Ventilation Shaft",
    "objects": [
        "idle_shaft_tube_left",
        "idle_shaft_tube_right",
        "wall_scratches",
        "vent_old_remains",
        "vent_maintenance_hatch",
        "nav_act1_ventilation_shaft_to_act1_containment_corridor",
        "nav_act1_vent_entry_to_act1_vent_junction",
    ],
    "background_key": "act1_ventilation_shaft",
    "background_file": "backgrounds/act1_ventilation_shaft.webp",
    "sprite_filter": "brightness(0.65) sepia(0.2)",   # the hero and the pixel sprites lit like the room (cut-outs: LIT_BY_ITSELF); 0.65: at 0.8 he, the bones and the hatch were 80-115% brighter than the dark shaft (sprite-light lint)
    "hints": [
        H("Someone got this far before me and cut a map into the wall. They got no further.",
          nudge="Someone came through here before me. In a hurry.", nudge_voice=VO("vs_nudge_before")),
        H("A Hand on the scratch marks copies their map: the way through the ducts, and the skulls on the ducts that breathe fire.", when=[NHAS("ventilation_map")],
          nudge="Those marks on the wall aren't random.", nudge_voice=VO("vs_nudge_marks")),
        H("A Look at my map in my items: from the junction it's east, then the long way round to the north-west, and the left tunnel is a dead end.", when=[HAS("ventilation_map")],
          nudge="I've got a map. I should probably look at it."),
    ],
    "character": {"x": 542, "y": 598, "facing": "up", "sprite_set": "idle"},
    "ambient_lighting": {
        "lights": [
            light(0.3, 0.3, 0.2, [200, 60, 40], 0.8, 0.4, 0.25, 0),
            light(0.7, 0.35, 0.18, [180, 50, 30], 0.9, 0.35, 0.2, 1.5),
            light(0.5, 0.4, 0.3, [60, 180, 140], 0.4, 0.25, 0.25, 0.5),
        ],
        "flicker": True,
    },
    "ambient_audio": "audio/ambient_industrial.mp3",
    "walk_area": {**FLOOR("act1_ventilation_shaft"),   # traced from its floor mask (scripts/build_floor_masks.py)
                  "depth_scale": {"far_y": 489, "far": 0.8, "near_y": 719, "near": 1.15}},   # he grows toward the camera (round 12: drawn flat at 0.35 he was a child beside the furniture)
    # the owner's "Alarm" goes on down the shaft (the hunters are out whenever he is here): the vents' chiptune
    # stand-in started here 6 dB louder than the score, a placeholder in the last room of the floor
    "music": "audio/music/alarm.mp3",
    "enter_sound": "crawl",
    # red dust hanging in the draught, and now and then a hot drop falling from the right-hand tube's end
    "particles": [
        {"kind": "drift", "region": [[330, 150], [1000, 150], [1000, 640], [330, 640]], "count": 10, "angle": 200,
         "spread": 30, "speed": 6, "sway": 4, "size": [1, 2.2], "period": [8, 14], "color": [255, 150, 120], "opacity": 0.18},
        {"kind": "sparks", "region": {"x": 684, "y": 92, "width": 24, "height": 10}, "first": 4, "every": [6, 12],
         "count": 2, "angle": 95, "spread": 15, "speed": 30, "gravity": 260, "period": [0.7, 1.1], "size": [1.5, 2.5],
         "color": [255, 120, 80], "opacity": 0.8},
    ],
}

# ── objects (their ids are listed in the views above, in that order) ────────────────────────────────────────────────────

wall_scratches = obj("wall_scratches", "Scratch Marks",
    "Deep scratches gouged into the shaft walls. Someone escaped this way before.",
    128, 281, 169, 292, visual={"color": "#4a3a2a", "label": "Scratches", "animation": "glimmer"},
    interactions=[
        I("look", M("My map, cut into the wall: east from the junction to the lever, back west past the skull, and on. The left tunnel is the dead end. And the Keth-Vari's three crossed squares, which this wall doesn't know about."), when=[HAS("ventilation_map"), F("vent_route_known")]),
        I("look", M("My map, cut into the wall: east from the junction to the lever, back west past the skull, and on. The left tunnel is the dead end. I've got all of it."), when=[HAS("ventilation_map")]),
        I("look", M("Gouges in the walls: arrows and a crude map of the ducts. A junction ahead splits left and right. The right way is marked with arrows; the left ends in a deep, angry X.", voice=VO("vs_scratches_look"))),
        I("hand", [
            # the item is a plate (torn, as its Look says): a beat after his voiced line says where it came from (unvoiced)
            SEQ(BEAT(M("I memorize the scratch-map, drawn north-up: from the junction an arrow runs EAST to a little lever, then all the way back WEST past here to a skull (bad air) and on, deeper. Little skulls mark ducts that breathe fire.", voice=VO("vs_scratches_hand"))),
                BEAT(M("Wedged under the bones, a scrap of hull plate with the same map scratched into it, its right half snapped off. I take it."), after_voice=True),
                in_view=True),
            ADD("ventilation_map"),
            ANIM("wall_scratches"),
            SOUND("discovery"),
            SF("ventilation_map_found"),
            SCORE("ventilation_map_found", 3),
        ], when=[NHAS("ventilation_map")]),
        I("talk", M("\"Thanks,\" I tell whoever made these. The grooves are too deep for fingernails.")),
        I("move", M("The scratches are cut into the wall itself. I can take the map with me. The wall stays.")),
    ], look_range=130)

vent_old_remains = obj("vent_old_remains", "Old Bones",
    "The scattered bones of someone who didn't make it through the shaft.",
    672, 629, 110, 90, color="#4a4a3a", label="Bones",
    shadow={"offset_x": 0, "offset_y": 2, "opacity": 0.7, "width": 60, "height": 10},
    # graded like the hatch, a touch darker in the tube's shadow at its base (round 13: a cool grey pile read as a cut-out)
    sprite=sprite_file("sprites/vent_old_remains.png", scale=0.16, filter="brightness(0.52) sepia(0.55) saturate(1.3) hue-rotate(-20deg)"),
    interactions=[
        I("look", M("Old, dry bones, and one finger worn down to the knuckle from scratching the map into these walls. Not Okafor: he never got this far. Somebody before him, then, and somebody before them. I turn his ring over in my pocket. Day seven is mine, and I'm not stopping here.", voice=VO("shaft_bones_okafor")), when=[HAS("wedding_ring")]),
        I("look", M("Old, dry bones, scraps of pod-stuff, and one finger worn down to the knuckle. I think that finger drew the map on these walls. It never got to use it.")),
        I("talk", M("\"I'll make it,\" I tell the bones. They're polite enough not to mention how many have said that.")),
    ], look_range=150)

vent_maintenance_hatch = obj("vent_maintenance_hatch", "Maintenance Hatch",
    "A sealed maintenance panel in the shaft wall.",
    778, 456, 137, 206, state="sealed", color="#3a3a4a", label="Hatch", walk_to=(692, 702, "right"),
    # tinted with the shaft's red emergency light (round 12: grey, it read as pasted on the red tube)
    sprite=sprite_file("sprites/maintenance_hatch.png", scale=0.22, filter="brightness(0.62) sepia(0.5) saturate(1.4) hue-rotate(-20deg)"),
    interactions=[
        I("look", M("A maintenance hatch, its organic rivets calcified shut. Through its little window: a tangle of pumping veins and nerve-like fibres."), when=[ST("vent_maintenance_hatch", "sealed")]),
        I("hand", M("The rivets flex but hold; the ship has grown them shut. And the veins behind that window don't look like a way out."), when=[ST("vent_maintenance_hatch", "sealed")]),
        I("talk", M("I knock. A hollow echo: there's space behind it.")),
    ], look_range=150)

nav_act1_ventilation_shaft_to_act1_containment_corridor = obj("nav_act1_ventilation_shaft_to_act1_containment_corridor", "Back to Corridor",
    "The shaft opening leads back up to the containment corridor.",
    300, 657, 387, 63, color="rgba(70, 130, 180, 0.25)", label="Back",
    interactions=[
        I("look", M("The opening behind me leads back up to the Containment Corridor.")),
        I("move", [
            VIEW("act1_containment_corridor", at={"x": 480, "y": 578, "facing": "down"}),
            M("I haul myself back up into the Containment Corridor."),
        ]),
        I("hand", M("I brace against the walls and pull myself back toward the corridor.")),
        I("talk", M("My voice bounces up the shaft toward the corridor.")),
    ])

nav_act1_vent_entry_to_act1_vent_junction = {
    "id": "nav_act1_vent_entry_to_act1_vent_junction",
    "name": "Shaft Ahead",
    "description": "The shaft continues forward into branching darkness.",
    "position": {"x": 416, "y": 163},
    "size": {"width": 259, "height": 312},
    "visual": {"color": "rgba(100, 130, 200, 0.2)", "label": "Forward", "nav": True},
    "interactions": [
        I("look", M("The shaft ahead splits several ways. Red emergency lights flicker in the distance.")),
        I(
            "move",
            [
                VIEW("act1_vent_junction", at={"x": 480, "y": 681, "facing": "down"}),
                M("I crawl forward. The walls pulse faintly. Ahead, the tunnel opens into a junction."),
                SF("in_vents"),
                IF([ANY(F("promised_freedom"), F("prisoner_fed"))], [SF("keth_path", "ally")], [
                    IF([
                        ALL(NF("promised_freedom"), NF("prisoner_fed"), ANY(F("prisoner_bond", "pragmatic"), F(
                            "prisoner_bond",
                            "silent",
                        ))),
                    ], [SF("keth_path", "enemy")], [SF("keth_path", "none")]),
                ]),
                IF([
                    ANY(F("promised_freedom"), F("prisoner_fed")),
                    NF("keth_gave_helmet"),
                    NHAS("emergency_suit_helmet"),
                ], [
                    M("Something clatters down a side duct and rolls to my feet: a Choir breathing helmet, far too big, tied up in a strip of shed grey skin."),
                    M("For the bad air, small one. Your kind breathes so much.", style="telepathic"),
                    ADD("emergency_suit_helmet"),
                    SF("keth_gave_helmet"),
                    SF("emergency_helmet_taken"),
                    SCORE("emergency_helmet_taken", 2),
                    {"type": "equip_item", "item": "emergency_suit_helmet"},
                ]),
                CHECKPOINT("outer", text="the vent junction", no_undo=True),
            ],
        ),
        I("hand", M("Air flows from ahead, warm as breath. Onward, then.")),
        I("talk", M("My voice echoes down the shaft and comes back wrong.")),
    ],
}

VIEWS = [act1_ventilation_shaft]
OBJECTS = [
    IDLE("shaft_tube_left", "Ceiling tube"),
    IDLE("shaft_tube_right", "Ceiling tube"),
    wall_scratches,
    vent_old_remains,
    vent_maintenance_hatch,
    nav_act1_ventilation_shaft_to_act1_containment_corridor,
    nav_act1_vent_entry_to_act1_vent_junction,
]
