"""The first floor's items, combinations, events (the atmosphere beats, the Curator sighting, the alarm escape),
patrols (the hunter sweep, the alarm's corridor drone) and the lab terminal's keypad.

Written into scenario.json by scripts/build_first_floor.py. Item ids are not object ids: use_item, has_item and
combinations take the ITEM id. Consumption is always explicit (remove_item, consumes).
"""
from ._kit import *
from ._kit import _SCN
import glob, os

# ── items ───────────────────────────────────────────────────────────────────────────────────────────────────────────────

# The map's you-are-here layers, one per maze room: closeups/maze_map_here_<view>.png (scripts/draw_maze_map.py).
_MAP_HERE = [{"image": f"closeups/{os.path.basename(p)}", "when": [INV(os.path.basename(p)[len("maze_map_here_"):-4])]}
             for p in sorted(glob.glob(os.path.join(_SCN, "closeups", "maze_map_here_*.png")))]

ITEMS = [
    item(
        "empty_sample_jar",
        "Empty Sample Jar",
        "A small bio-organic jar from the processing lab, now empty. Good for liquid samples.",
        "A little jar of ship-stuff, seal broken but intact. It could hold a few ounces of liquid.",
        icon="jar",
        examine=[
            I("look", M("A little jar of ship-stuff, seal broken but intact. It could hold a few ounces of liquid.")),
            I("hand", M("Lighter than glass and slightly warm. It still smells of formaldehyde, or the alien equivalent.")),
        ],
    ),
    item(
        "stasis_fluid_vial",
        "Stasis Fluid Vial",
        "A vial of amber stasis fluid from my broken pod, still faintly shimmering.",
        "Warm, thick, faintly glowing amber. It kept me and hundreds of others under. Alien, but built to keep things alive.",
        icon="vial",
        icon_file="items/stasis_fluid_vial.png",
        examine=[
            I("look", M("Warm, thick, faintly glowing amber. It kept me and hundreds of others under. Alien, but built to keep things alive.")),
            I("hand", M("I swirl it. It moves like honey and clings to the glass.")),
        ],
    ),
    item(
        "pod_glass_shard",
        "Pod Glass Shard",
        "A curved shard from my broken stasis pod. Sharp enough to cut.",
        "Translucent, curved, stained amber, razor-edged. Some composite stronger and lighter than glass.",
        icon="shard",
        icon_file="items/pod_glass_shard.png",
        examine=[
            I("look", M("Translucent, curved, stained amber, razor-edged. Some composite stronger and lighter than glass.")),
            I("hand", M("I test the edge on my thumb. Blood, immediately. Careful with this.")),
        ],
    ),
    item(
        "surgical_probe",
        "Surgical Scalpel",
        "An alien surgical instrument: bone-like, with a needle tip and a scalpel edge.",
        "Grown, not made: a needle point on one end, an edge on the other sharp enough to shave with. The grip's made for longer fingers, but it'll do.",
        icon="probe",
        icon_file="items/surgical_probe.png",
    ),
    item(
        "containment_key_card",
        "Pulsing Key Card",
        "A bio-organic access card from the security hub. Pulses faintly.",
        "Something like compressed cartilage laced with glowing circuits, pulsing like a heartbeat. Keyed to containment deck security.",
        icon="card",
        icon_file="items/containment_key_card.png",
    ),
    item("data_crystal_personal_log", "Odd Data Crystal", "A small data crystal from the specimen archive, filed in the wrong slot.", [
        M("Thumb-sized and faceted, its light shifting as I tilt it. A Choir personal log, holding a fragment of a translation cipher. Piece one of four."),
        SF("cipher_fragment_1_found"),
    ], icon="crystal", icon_file="items/data_crystal_personal_log.png"),
    item(
        "nutrient_paste_tube",
        "Nutrient Paste Tube",
        "A tube of grey nutrient slurry from the feeding station. Smells like wet cardboard and pennies.",
        "Specimen feed, nutritionally complete for a dozen species and appetizing to none. The things in the cages might not be so fussy.",
        icon="tube",
        icon_file="items/nutrient_paste_tube.png",
    ),
    {
        "id": "specimen_tag",
        "name": "Specimen Tag",
        "description": "My own specimen tag from the stasis pod. Proof of what I am to them.",
        "icon": "tag",
        "examine": [
            I("look", [
                M("Four characters, scratched in order on the front: the cataloguer's code. The seventh mark is pulsing now, fast, like it's angry. I don't know what happens when it goes dark, but the alarm brought it closer."),
                CLOSEUP("closeups/tag_code.webp"),
            ], when=[F("tag_code_scratched"), F("security_locks_overridden")]),
            I("look", [
                M("Four characters, scratched in order on the front: the cataloguer's code. The last of the seven marks has started to glow. Whatever day seven is, it's started."),
                CLOSEUP("closeups/tag_code.webp"),
            ], when=[F("tag_code_scratched"), F("curator_glimpsed")]),
            I("look", [
                M("Four characters, scratched in order on the front: the cataloguer's code. On the back, a ring of seven marks, six of them dark."),
                CLOSEUP("closeups/tag_code.webp"),
            ], when=[F("tag_code_scratched")]),
            I("look", M("A ring of seven marks on the back. The seventh mark is pulsing now, fast, like it's angry. I don't know what happens when it goes dark, but the alarm brought it closer."), when=[F("security_locks_overridden")]),
            I("look", M("A ring of seven marks on the back. The last of the seven marks has started to glow. Whatever day seven is, it's started."), when=[F("curator_glimpsed")]),
            I("look", M("On the back, a ring of seven marks, six of them dark. One left, and it isn't only mine.")),
        ],
        "icon_file": "items/specimen_tag.png",
    },
    item(
        "emergency_suit_helmet",
        "Emergency Suit Helmet",
        "An alien emergency helmet. Too big for me, but it works.",
        "Made for a Choir skull, so it sits on me like a fishbowl, but the visor seals and the air system works. Good against vacuum and toxic air.",
        icon="helmet",
        icon_file="items/emergency_suit_helmet.png",
        # worn: one picture drawn on his head's point in every frame (scripts/build_helmet_anchors.py)
        wearable=sidecar("helmet_wearable.json")["wearable"],
    ),
    item("ventilation_map", "Ventilation Map", "The vents, scratched on a metal plate by someone who got this far: the Outer Ducts, the Gut, the Purge Core. Look at it to read it.", [
        # scripts/draw_maze_map.py draws the plate and a you-are-here mark for each room of the maze (REVAMP.md)
        CLOSEUP("closeups/maze_map.png", layers=_MAP_HERE),
        M("The Outer Ducts along the bottom, the colony's Gut in the middle, the Purge Core on top, and the airlock past it. The scratched ring is where I am."),
    ], icon="map", icon_file="items/ventilation_map.png"),
    item(
        "restraint_strap",
        "Restraint Strap",
        "A long restraint strap cut from a processing-lab table. Tougher than any rope.",
        "Thick, leathery and warm, strong enough to hold many times my weight. On its own, there's nothing to anchor it with.",
        icon="strap",
        icon_file="items/restraint_strap.png",
    ),
    item(
        "carcass_hook",
        "Carcass Hook",
        "A barbed bio-metal hook from the morgue, for dragging bodies out of drawers.",
        "Curved like a talon, with a backward barb and a thick eyelet. It would bite into any edge. Shame there's nothing tied to it.",
        icon="hook",
        icon_file="items/carcass_hook.png",
    ),
    item(
        "grappling_line",
        "Grappling Line",
        "A carcass hook knotted to a length of restraint strap. Crude, but it will hold.",
        "The strap cinched through the hook's eyelet with the best knot I know. Throw it, let the barb bite, and it'll take my weight.",
        icon="hook",
        icon_file="items/grappling_line.png",
    ),
    item(
        "wedding_ring",
        "Wedding Ring",
        "A plain gold band from the dead man in the morgue.",
        "Engraved inside, worn almost smooth: 'M & J. Always.' No use to me at all, and the most human thing on this ship.",
        icon="ring",
        icon_file="items/wedding_ring.png",
    ),
]

# Each story item's own catch-all, used on a thing with no answer for it (items[].fallback, checked after the thing's own
# fallbacks and before setting.fallbacks): the item's character instead of a generic shrug (round 13, AI Agent).
ITEM_FALLBACK = {
    "pod_glass_shard": ["I'm not cutting the {object}. The shard's the only blade I trust.",
                        "The shard's edge skates off the {object}. I keep my thumb out of it this time."],
    "surgical_probe": ["The scalpel's too fine for the {object}. It was grown for slicing smaller things than that.",
                       "I hold the scalpel near the {object} and think better of it."],
    "containment_key_card": ["No slot on the {object}. The card keeps pulsing, patient as a heartbeat.",
                             "I press the card to the {object}. It pulses. Nothing else does."],
    "specimen_tag": ["My tag against the {object}. Six dark marks, one lit, and nobody reading them.",
                     "The {object} doesn't care what number I am."],
    "nutrient_paste_tube": ["The {object} doesn't eat. Something on this deck does.",
                            "I'm not smearing ship food on the {object}."],
    "stasis_fluid_vial": ["Not on the {object}. This stuff kept me alive for who knows how long. I'm saving it.",
                          "The fluid sloshes, amber and warm. The {object} isn't what it's for."],
    "empty_sample_jar": ["Nothing in the {object} I want to bottle.",
                         "The jar's for something liquid. The {object} isn't."],
    "restraint_strap": ["The strap would hold the {object}, but the {object} isn't going anywhere.",
                        "Strong enough to hang my weight from. Not from the {object}, though."],
    "carcass_hook": ["I'm not hooking the {object}. The hook wants something to swing from, or across.",
                     "The hook clinks off the {object}."],
    "grappling_line": ["Nothing on the {object} to throw a line at.",
                       "I coil the line back up. The {object} isn't a gap."],
    "wedding_ring": ["Not this. Okafor's ring goes home with me, not on the {object}.",
                     "I close my hand on the ring and leave the {object} alone."],
    "data_crystal_personal_log": ["The crystal flickers near the {object}. Wrong kind of reader.",
                                  "Whatever's on this crystal, the {object} can't play it."],
}
for _it in ITEMS:
    if _it["id"] in ITEM_FALLBACK:
        _it["fallback"] = ITEM_FALLBACK[_it["id"]]


# ── combinations ────────────────────────────────────────────────────────────────────────────────────────────────────────

COMBINATIONS = [
    {"items": ["restraint_strap", "carcass_hook"], "result": "grappling_line", "consumes": True, "message": "I thread the strap through the hook's eyelet, cinch it and haul with all my weight. It holds: a grappling line.", **({"voice": VO("combo_grappling_line")} if VO("combo_grappling_line") else {})},
]

# ── events ──────────────────────────────────────────────────────────────────────────────────────────────────────────────

EVENTS = [
    {
        "id": "pod_fluid_drains",
        "trigger": ALL(AFTER(10), INV("act1_stasis_hold"), BEFORE(60)),
        "one_shot": True,
        "effects": [
            M("The last of the fluid drains from my pod, and I shiver. Around me, other pods glow. A few of their occupants are moving.", voice=VO("st_pod_drains")),
            SOUND("audio/pod_drain.mp3"),
        ],
    },
    {
        # The Keth-Vari's first meeting was cut short (he walked out before its choices): the next Talk starts it again.
        "id": "keth_talk_dropped",
        "trigger": ALL(NOT_IN("act1_feeding_station"), F("keth_talking")),
        "one_shot": False,
        "effects": [SF("keth_talking", "false")],
    },
    {
        # The same for the later talks' choices (keth_facing: only the sprite reads it).
        "id": "keth_face_dropped",
        "trigger": ALL(NOT_IN("act1_feeding_station"), F("keth_facing")),
        "one_shot": False,
        "effects": [SF("keth_facing", "false")],
    },
    {
        # Once he has fed it or promised it, the Keth-Vari notices when he comes back (keth_missed: he has left since).
        "id": "keth_missed",
        "trigger": ALL(NOT_IN("act1_feeding_station"), ANY(F("prisoner_fed"), F("promised_freedom")), NF("prisoner_freed")),
        "one_shot": True,
        "effects": [SF("keth_missed")],
    },
    {
        "id": "keth_welcome_back",
        "trigger": ALL(INV("act1_feeding_station"), F("keth_missed"), NF("prisoner_freed")),
        "one_shot": True,
        "effects": [
            DELAY(1.2, [M("You came back. Most do not.", style="telepathic", voice=VO("keth_welcome"))], chain=True),
        ],
    },
    {
        "id": "distant_curator_patrol",
        "trigger": ALL(AFTER(45), NF("curator_glimpsed"), NF("in_vents"), PHASE("awakening")),
        "one_shot": True,
        "effects": [
            M("Click. Click. Click. Far below, precise footsteps on grating. Somebody down there walks like they own the place."),
            SOUND("audio/curator_steps.mp3"),
        ],
    },
    {
        "id": "specimen_stirs",
        "trigger": ALL(AFTER(120), INV("act1_stasis_hold"), BEFORE(360), NF("curator_glimpsed"), NF(
            "alarm_hunters_out",
        )),
        "one_shot": True,
        "effects": [
            M("A nearby pod rattles. The thing inside opens its eyes, unfocused, and closes them. Not all the specimens are dead.", voice=VO("st_pod_rattles")),
            SOUND("audio/pod_rattle.mp3"),
            CUE("shake"),
        ],
    },
    {
        "id": "ship_pulse",
        "trigger": ALL(AFTER(240), NF("in_vents"), PHASE("awakening"), NF("alarm_hunters_out"), NF(
            "curator_seen_in_hold",
        )),
        "one_shot": True,
        "effects": [
            M("The veins in the walls brighten, then fade, like a heartbeat. I get the feeling the ship just noticed something."),
            CUE("flicker"),
        ],
    },
    {
        # The sighting on the hub's monitors: he walks in to three dark screens, turns, and they warm up one by one
        # (hub_screens_on: a line, static, then each room live, with the CRT power-on), the camera pushes in, the
        # cutscene plays ("Huh? The monitors just woke up...": its lines and timing are CUTSCENES["curator_glimpse"]
        # in game.py). The hunt starts as it begins. The screens' flag rides a plain delay, not a later beat, so they
        # come on even if he walks straight out; every later visit finds them on.
        "id": "curator_glimpse",
        "one_shot": True,
        "trigger": ALL(INV("act1_security_hub"), NF("curator_glimpsed"), NF("security_locks_overridden")),
        "effects": [
            SF("curator_glimpsed"),
            SF("curator_named"),
            DELAY(2.2, [SF("hub_screens_on")]),
            # the glimpse is over (the beats' 5.5 s, the cutscene's 14.4 s, "...Fantastic."): Relay's count waits for it
            # (relay_payoff). A plain delay, so it holds even if he walks out first (then Relay is on his next visit).
            DELAY(26, [SF("glimpse_done")]),
            SEQ(
                BEAT(SET_CHAR(facing="down"), wait=1.3),
                BEAT(SET_CHAR(facing="left"), SOUND("audio/crt_power_on.mp3"), wait=0.9),
                BEAT(ZOOM([454, 238], 1.35, 1.6), wait=1.6),   # once the screens are on (1.4 s warm-up)
                BEAT(CUTSCENE("curator_glimpse", then=[
                    SOUND("audio/alarm_hunt.mp3"),
                    M("And now something's skittering around out there. Looking for me. Fantastic.", voice="audio/voice/glimpse_5.mp3"),
                ]), wait=1.7),
                in_view=True,
            ),
        ],
    },
    {
        # Relay Control pays off: the dispatcher from the opening, faint on the hub's console after the sighting, still
        # counting stars, one short (the ship that took him is in the way). He has no way to answer. It comes through
        # the first time he is in the Security Hub after the glimpse (round 12: it used to wait for the console's feeds,
        # which the winning route never touches, so a player going straight for the button missed the best payoff).
        "id": "relay_payoff",
        "one_shot": True,
        # Round 13: after the glimpse is over (glimpse_done, a delay as long as the glimpse), so
        # the joke never lands inside the scariest beat; its lines wait for "...Fantastic." to be said.
        "trigger": ALL(INV("act1_security_hub"), F("glimpse_done"), NF("relay_heard")),
        "effects": [
            SF("relay_heard"),
            SEQ(
                BEAT(SOUND("intro/audio/radio_squelch.mp3"), wait=3),
                BEAT(M("...Outrider, this is Relay Control. Star-field reference: four thousand, one hundred and eleven. That is one fewer than this morning. Please advise. Outrider, respond.", style="radio", journal=True), wait=0.4),
                BEAT(M("\"Relay! I'm here! Tell Dana I'm...\" The console has no microphone. Of course it doesn't. Somewhere out there, a very polite android is counting the stars, and one of them is the ship I'm standing in."), wait=7),
                in_view=True,
            ),
        ],
    },
    {
        # The one time he sees the Curator in person: it stands on the far ledge, he freezes. No joke here: the release
        # comes later ("The railing's still warm..."). The hunter patrol stands down for the beat (curator_on_ledge).
        "id": "curator_in_hold",
        "one_shot": True,
        "trigger": ALL(INV("act1_stasis_hold"), F("curator_glimpsed"), NF("alarm_hunters_out"), NF("curator_seen_in_hold")),
        "effects": [
            SF("curator_seen_in_hold"),
            SF("curator_on_ledge"),
            SHOW("stasis_curator"),
            DELAY(8.2, [HIDE("stasis_curator"), SF("curator_on_ledge", "false")]),   # it leaves whether he stays or not
            SEQ(
                BEAT(ZOOM([742, 430], 1.35, 2.5), SOUND("intro/audio/sting_dread.mp3"), wait=0.8),
                BEAT(M("(whispering) \"Don't move. Don't. Move.\"", voice=VO("curator_hold_whisper")), wait=2.4),
                BEAT(ZOOM([480, 360], 1, 1.6), wait=2),
                BEAT(SOUND("audio/curator_steps.mp3"), wait=3.6),
                in_view=True,
            ),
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
            # two beats, not one three-row subtitle at the floor's biggest moment (round 12)
            # a staged moment (lock_input): a click skips one line at a time and never drops "The vent, now." (a click
            # on the floor used to cut the rest of the walk-in's words, the clue with them)
            SEQ(BEAT(M("The alarm is everywhere. With a hiss and a clang, the floor grate lurches off its bolts and red light pours up from the shaft.", lock_input=True)),
                BEAT(M("Behind the side doors, something fast is clicking. Lots of somethings. The vent, now.", lock_input=True), wait=4.5),   # the first beat's reading time (it has no voice yet)
                in_view=False),
            DELAY(5, [
                IF([ANY(F("promised_freedom"), F("prisoner_fed")), NF("vent_route_known")], [
                    M("Small one. Before the dark. Come to my cage, and look down.", style="telepathic"),
                ]),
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
            DELAY(1.6, [DIE("Caught", "A hunter drone was waiting by your old pod, and it is delighted to see you. You are filed as 'recovered' before the door has finished opening.\n\nAfter the alarm the hunters were waiting behind the side doors, and you could hear them there. Only the cages down the far end were quiet. The way on was the open vent in the corridor floor.", sound="audio/deaths/caught_drone.mp3", **NARRATED("death_caught_stasis"))]),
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
            DELAY(1.6, [DIE("Caught", "Two hunters were waiting over the tables, and the tables have plenty of straps left.\n\nAfter the alarm the hunters were waiting behind the side doors, and you could hear them there. Only the cages down the far end were quiet. The way on was the open vent in the corridor floor.", sound="audio/deaths/caught_drone.mp3")]),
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
            DELAY(1.6, [DIE("Caught", "You went back for one last look, and so did the hunter drone. It was already sitting on the big red button, as if it knew whose hand had pressed it.\n\nAfter the alarm the hunters were waiting behind the side doors, and you could hear them there. Only the cages down the far end were quiet. The way on was the open vent in the corridor floor.", sound="audio/deaths/caught_drone.mp3")]),
        ],
    },
    {
        "id": "alarm_morgue",
        "one_shot": False,
        "trigger": ALL(INV("act1_morgue"), F("alarm_hunters_out")),
        "effects": [
            SHOW("alarm_hunter_morgue"),
            SOUND("alarm"),
            M("Something is bent over the drawers, sorting. A hunter drone lifts from the slab and turns its lens on me."),
            DELAY(1.6, [DIE("Caught", "A hunter drone was sorting the morgue drawers. It sorted you.\n\nAfter the alarm the hunters were waiting behind the side doors, and you could hear them there. Only the cages down the far end were quiet. The way on was the open vent in the corridor floor.", sound="audio/deaths/caught_drone.mp3")]),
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
            DELAY(1.6, [DIE("Caught", "In the hologram's light, a hunter drone saw you first. Your crystal goes on the shelf with all the others.\n\nAfter the alarm the hunters were waiting behind the side doors, and you could hear them there. Only the cages down the far end were quiet. The way on was the open vent in the corridor floor.", sound="audio/deaths/caught_drone.mp3")]),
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

# ── patrols ─────────────────────────────────────────────────────────────────────────────────────────────────────────────

PATROLS = [
    {
        "id": "hunter_patrol",
        "name": "Hunter drone searching for the missing specimen",
        "when": [F("curator_glimpsed"), NF("alarm_hunters_out"), NF("curator_on_ledge")],
        "period": 45,
        "warn_seconds": 9,
        "warn_sound": "patrol",
        "enter_sound": "patrol",
        "notice_seconds": 0.5,
        "warn_message": "A low hum and the tick of jointed legs. Something is coming this way.",
        "sprite": sprite_file("sprites/hunter_drone.png", columns=4, frame_rate=4, scale=0.3),
        "shadow": {"width": 64, "height": 13, "opacity": 0.55, "offset_y": 22, "color": "rgba(4,22,20,0.95)"},
        "stops": [
            {
                "views": ["act1_stasis_hold", "act1_cataloguer_closeup"],
                "enter": 0,
                "leave": 5,
                "path": [[470, 745], [400, 672], [300, 600], [255, 482]],
                "warn_message": "A hum and fast-ticking legs from the far side of the hold: a hunter drone, searching for me, coming this way. Out of its way, or back into my pod.",
                "warn_voice": "audio/voice/patrol_warn_stasis_v2.mp3",
                "safe_when": [F("on_far_ledge")],
                "nearby_message": "From the Stasis Hold, a hunter drone's hum and the tick of its legs along the walkway.",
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
            IF([NF("drone_grace")], [
                SF("drone_grace"),
                SOUND("patrol"),
                CUE("red_pulse"),
                M("The lens snaps onto me... and it hums, uncertain, at the goo still on my clothes. It reads me as a leaking specimen and moves on. That won't work twice."),
            ], [DIE("Caught", "The drone's eye goes from amber to red. It hums the same three notes it hums for every runaway, and it is very proud of itself.\n\nYou can hear it coming. When the ticking starts, leave the room or hide (your old pod, the archive benches). The Security Hub's feeds show its rounds.", sound="audio/deaths/caught_drone.mp3")]),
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
        "sprite": sprite_file("sprites/hunter_drone.png", columns=4, frame_rate=4, scale=0.3),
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
        "on_caught": [IF([NF("alarm_drone_grace")], [
            SF("alarm_drone_grace"),
            SOUND("patrol"),
            CUE("red_pulse"),
            M("Its lens sweeps over me and stalls on the alarm light, confused by the strobe. I get one second, and I won't get two. The vent. Now."),
        ], [DIE("Caught", "The drone hums happily. Something tall files you under 'returned, slightly damp'.\n\nAfter the alarm a drone comes down the corridor every thirty seconds, and you hear it coming. The way out is the open vent in the corridor floor.", sound="audio/deaths/caught_drone.mp3")])],
    },
]

# ── puzzle widgets ──────────────────────────────────────────────────────────────────────────────────────────────────────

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
                "The display flashes red. A dry, disapproving buzz. Four characters, in order: if I've seen them anywhere (jars, labels, my own tag), that's the order.",
                "Red again. The terminal hums, unimpressed.",
                "Wrong. These are the same flowing characters I've seen on labels all over the ship. Somewhere, four of them are written down in order.",
                "Nothing. Guessing could take me all day. Somebody on this deck must have written the right four down.",
            ],
            "reference": {"image": "ui/code_reference.webp", "when": [F("lab_code_known")]},
        },
        "on_solve": [
            # two beats, not four subtitle rows over the screen that just changed; he names the button only once he has
            # seen it (curator_glimpsed: his first entry into Security)
            SEQ(BEAT(M("I press the four characters from the specimen displays, in order. The keys flush green and the screens unlock.")),
                BEAT(IF([F("curator_glimpsed")],
                        [M("A red symbol pulses at the foot of the screen: the same mark as on the big red button in Security. The override is armed.")],
                        [M("A red symbol starts pulsing at the foot of the screen. Somewhere across the deck, something clunks, like a safety catch coming off.")]),
                     wait=4)),   # the first beat's reading time (unvoiced: after_voice would not wait)
            SOUND("discovery"),
            SF("terminal_unlocked"),
            SCORE("terminal_unlocked", 5),
            ANIM("lab_terminal_keypad"),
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
