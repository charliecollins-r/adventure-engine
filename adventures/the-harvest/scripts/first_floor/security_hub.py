"""Security Hub: The key card, the console map, the live monitors and camera feeds, and the Emergency Override. The Curator sighting plays the first time he walks in (see EVENTS in shared.py).

Part of The Harvest's first floor, declared here and written into adventure.json by scripts/build_first_floor.py
(`python3 scripts/make.py first_floor`). Edit this file, never adventure.json's copy: the next build puts this back.
Helpers are tools/advkit's: obj() an object (hotspot box top-left x, y, w, h; a sprite's x, y is its feet), I() an
interaction, M() a line, F/NF a flag is/isn't set, HAS an item held, SF set a flag, SCORE points once, H() a hint (its
nudge comes on the first ask), light() an ambient light. Interactions are first-match: the specific ones come first.
Hints are last-match: the general ones come first.
"""
from ._kit import *
from .stasis_hold import TALLY, TALLY_TALK, TALLY_WRONG, ASK_TALLY, TALLY_FILTER, READ_S

# ── the view act1_security_hub ──────────────────────────────────────────────────────────────────────────────────────────
SECURITY_HUB_LIGHTS = {
    "lights": [
        light(0.35, 0.3, 0.2, [60, 180, 200], 0.7, 0.35, 0.28, 0),
        light(0.65, 0.25, 0.18, [50, 160, 180], 0.8, 0.3, 0.22, 1),
        light(0.5, 0.4, 0.25, [40, 200, 160], 0.5, 0.25, 0.22, 2),
        light(0.2, 0.35, 0.15, [200, 50, 40], 1.2, 0.5, 0.2, 0),
    ],
}

act1_security_hub = {
    "id": "act1_security_hub",
    "name": "Security Hub",
    "objects": [
        "idle_hub_lamp",
        "idle_hub_capsule",
        "security_console",
        "hub_screen_right",
        "hub_screen_center",
        "hub_screen_middle",
        "hub_cover_open",
        "hub_override_lit",
        "hub_override_mark_shut",
        "hub_override_mark",
        "hub_override_button",
        "key_card_drawer",
        "overturned_chair",
        "nav_act1_security_hub_to_act1_containment_corridor",
        "security_black_cat",
        "tally_hub",
        "feed_barrier_flicker",
        "feed_keth_runner",
        "alarm_hunter_security_hub",
    ],
    "background_key": "act1_security_hub",
    "background_file": "backgrounds/act1_security_hub.webp",
    "sprite_filter": "brightness(0.85) saturate(0.85)",   # the hero and the pixel sprites lit like the room (cut-outs: LIT_BY_ITSELF)
    "hints": [
        H("The console, the big red button and the drawer on the wall are worth a closer Look.",
          nudge="A security office. Somebody watched this whole deck from here.", nudge_voice=VO("sh_nudge_office")),
        H("The console's feeds show the corridor and the cages live, so I can watch the drone go by and learn its timing.", when=[F("curator_glimpsed")],
          nudge="Those screens show the corridor. Handy, if something's out there."),
        H("The emergency override is dead until something arms it, maybe the Processing Lab terminal.", when=[NF("terminal_unlocked"), NF("security_locks_overridden")],
          nudge="A big red button that does nothing. Yet.", nudge_voice=VO("sh_nudge_button")),
        H("The jammed drawer holds key cards just out of reach, so I lever it with something thin and stiff, like the scalpel or a shard of pod glass.", when=[NHAS("containment_key_card")],
          nudge="Key cards, right there in that drawer, and my fingers are just too fat.", nudge_voice=VO("sh_nudge_cards")),
        H("I have the key card and the locks are open, so on to the vent in the corridor floor.", when=[HAS("containment_key_card"), F("security_locks_overridden")]),
        H("The override is armed, so I press the red button.", when=[F("terminal_unlocked"), NF("security_locks_overridden")],
          nudge="The button's lit now. That's either very good or very bad.", nudge_voice=VO("sh_nudge_lit")),
        H("Once the alarm goes I can't come back for things, and doors beyond the ducts will want a key card from this drawer.", when=[NF("security_locks_overridden"), NHAS("containment_key_card"), F("terminal_unlocked")],
          nudge="Before I press anything: am I carrying everything I'll need?", nudge_voice=VO("sh_nudge_pack")),
        H("Once the alarm goes I can't come back for things, and the fan on the console's map will want something thin and strong jammed in it, like a scalpel.", when=[NF("security_locks_overridden"), NHAS("surgical_probe"), F("terminal_unlocked")],
          nudge="Before I press anything: am I carrying everything I'll need?", nudge_voice=VO("sh_nudge_pack")),
    ],
    "character": {"x": 231, "y": 697, "facing": "left", "sprite_set": "idle"},
    "ambient_lighting": SECURITY_HUB_LIGHTS,
    "ambient_audio": "audio/ambient_ship_drone.mp3",
    "walk_area": {**FLOOR("act1_security_hub"),   # traced from its floor mask (scripts/build_floor_masks.py)
                  "depth_scale": {"far_y": 549, "far": 0.95, "near_y": 719, "near": 1.55}},   # he grows toward the camera (round 12: drawn flat at 0.35 he was a child beside the furniture)
    "lighting_variants": deck_lighting(SECURITY_HUB_LIGHTS),
}

# ── the view act1_security_cctv ─────────────────────────────────────────────────────────────────────────────────────────
act1_security_cctv = {
    "id": "act1_security_cctv",
    "name": "Security Feeds",
    "objects": [],
    "background_key": "act1_security_cctv",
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
        H("The arrows switch cameras, and anything sweeping the corridor or the cages shows up here first.",
          nudge="Three cameras: the hold, the corridor, the cages. Arrows to switch."),
        H("The drone crosses the corridor, then the cages, every 45 seconds, so I move between its sweeps.", when=[F("curator_glimpsed")],
          nudge="If I watch it go by once, I'll know when it's coming back."),
    ],
}

# The three big monitors are dark glass until the Curator sighting wakes them (hub_screens_on, set 2.2 s into
# curator_glimpse in shared.py, with audio/crt_power_on.mp3): each warms up, a line, static, then its room live.
SCREENS_POWER_ON = {"seconds": 1.4, "static": {"file": "sprites/feed_static.png", "columns": 4}}

# ── the Keth-Vari's escape on the middle monitor ────────────────────────────────────────────────────────────────────
# The middle monitor shows the Feeding Station at FEED_S of the stage, from its left edge (screen_feed focus 0.34 on a
# 126.8 x 122.7 box: the picture's left edge sits on the box's), so a point (x, y) of that room is on the screen at
# (FEED_X + x * FEED_S, FEED_Y + y * FEED_S). Two sprites drawn there in the feed's grade: the barrier's dying flare
# (scripts/build_feed_escape.py) and the Keth-Vari's own sheet at the feed's size, run from its cage (242, 448) across
# the room toward the archive door and off the picture's right edge (the feed shows the room to x 744).
FEED_X, FEED_Y, FEED_S = 556.5, 174.9, 0.1704
FEED_GRADE = "grayscale(1) sepia(1) hue-rotate(130deg) saturate(2.2) brightness(1.05) contrast(1.1)"
def _on_feed(x, y):
    return (round(FEED_X + x * FEED_S, 1), round(FEED_Y + y * FEED_S, 1))
FEED_RUN = [_on_feed(400, 470), _on_feed(720, 440), _on_feed(742, 438)]

# ── objects (their ids are listed in the views above, in that order) ────────────────────────────────────────────────────

security_console = obj("security_console", "Security Console",
    "The security console: a status screen with a deck map, and controls for the three big feeds.",
    406, 343, 406, 172, state="locked", color="#2a2a4a", label="Console",
    interactions=[
        I("look", SEQ(   # the map, then (its reading time later) the shopping list along the shaft, on the first Look
            BEAT(M("A deck map. Every door's a red padlock, and so is the grate in the corridor floor. Behind it, a shaft winds out to a hatch on the hull. One big symbol sits dark under a red cross: whatever it does, it isn't ready.", voice=VO("sh_console_map")),
                 SF("security_hub_accessed"), SF("console_map_read")),
            BEAT(M("Along the shaft: a skull in a cloud, then a spinning fan, then a hatch with the same card-slot symbol as the cards in that drawer. Somebody drew me a shopping list."),
                 wait=0.3),   # a timed line waits for the one being read (ADVENTURE_SCHEMA "Timed lines wait their turn")
        ), when=[NF("security_locks_overridden"), NF("console_map_read")]),
        I("look", [
            M("The map again: bad air, then a fan, then a hatch that wants a card from that drawer. In that order."),
            SF("security_hub_accessed"),
        ], when=[NF("security_locks_overridden"), F("console_map_read")]),
        I("look", [
            M("Every containment lock on the map is open now, and red warnings pulse across it. I did that."),
            SF("security_hub_accessed"),
        ], when=[F("security_locks_overridden")]),
        I("hand", [
            SF("security_hub_accessed"),
            IF([F("curator_glimpsed")], [M("Three live feeds: the hall I woke up in, the corridor outside, and a room of glowing cages. A hunter drone sweeps through on the same loop every forty-five seconds, since my pod turned up empty. Watch it go by, and I can time my moves around it.")], [
                M("Three live feeds: the hall I woke up in, the corridor outside, and a room of glowing cages. Every feed is still. Somewhere a hunter drone hangs folded in its cradle, waiting for a reason."),
            ]),
            SOUND("discovery"),
            SF("curator_location_known"),
            SCORE("curator_location_known", 2),
            VIEW("act1_security_cctv"),
        ], when=[NF("curator_location_known")]),
        I("hand", [
            SF("security_hub_accessed"),
            M("Back to the feeds: the hall, the corridor, the cages. The drone's loop runs every forty-five seconds."),
            VIEW("act1_security_cctv"),
        ], when=[F("curator_location_known")]),
        I("move", M("It's cabled into the floor, and it's the only thing on this ship that's helped me. I leave it be.")),
        I("talk", M("I mutter the symbols on the display. A few keep recurring. Status codes, maybe. Or countdowns.")),
        I("use_item", M("No slot for it. The console wants a hand, not a card."), item="containment_key_card"),
    ], look_range=180)

hub_screen_right = obj("hub_screen_right", "Right Monitor",
    "A monitor watching the corridor outside.",
    726.2, 171.1, 132, 122.7, color="rgba(120,255,200,0.15)", walk_to=False,
    screen_feed={
        "view": "act1_containment_corridor",
        "focus": {"x": 0.5, "y": 0.5},
        "radius": "22%",
        "opacity": 1,
        "filter": "grayscale(1) sepia(1) hue-rotate(130deg) saturate(2.2) brightness(1.05) contrast(1.1)",
        "when": [F("hub_screens_on")],
        "power_on": SCREENS_POWER_ON,
    },
    interactions=[
        I("look", M("Dark glass, for now. The console under it ticks, warming up."), when=[NF("hub_screens_on"), NF("security_locks_overridden")]),
        I("hand", M("Cold glass, and a faint tick from the console behind it."), when=[NF("hub_screens_on"), NF("security_locks_overridden")]),
        I("look", [
            SF("cctv_camera", "act1_containment_corridor"),
            M("The corridor outside, from a camera up near the ceiling. Every patrol has to come through there."),
            SF("curator_location_known"),
            SCORE("curator_location_known", 2),
            VIEW("act1_security_cctv"),
        ]),
        I("hand", [SF("cctv_camera", "act1_containment_corridor"), VIEW("act1_security_cctv")]),
        I("talk", M("The corridor camera doesn't care what I say. It's watching for feet.")),
    ])

hub_screen_center = obj("hub_screen_center", "Centre Monitor",
    "The big monitor in the middle, watching the hall I woke up in.",
    393.1, 181.2, 121.5, 112.8, color="rgba(120,255,200,0.15)", walk_to=False,
    screen_feed={
        "view": "act1_stasis_hold",
        "focus": {"x": 0.42, "y": 0.55},
        "radius": "22%",
        "opacity": 1,
        "filter": "grayscale(1) sepia(1) hue-rotate(130deg) saturate(2.2) brightness(1.05) contrast(1.1)",
        "when": [F("hub_screens_on")],
        "power_on": SCREENS_POWER_ON,
    },
    interactions=[
        I("look", M("The big centre screen, dark. A faint glow sits deep in the glass, like an eye half open."), when=[NF("hub_screens_on"), NF("security_locks_overridden")]),
        I("hand", M("I tap the dark glass. The console underneath clicks once, then again, slower."), when=[NF("hub_screens_on"), NF("security_locks_overridden")]),
        I("look", [
            SF("cctv_camera", "act1_stasis_hold"),
            M("My pod, live, still hanging open in the amber light. From up here it looks even less like home."),
            SF("curator_location_known"),
            SCORE("curator_location_known", 2),
            VIEW("act1_security_cctv"),
        ]),
        I("hand", [SF("cctv_camera", "act1_stasis_hold"), VIEW("act1_security_cctv")]),
        I("talk", M("I lean in to my own empty pod on the feed. Nobody home, which is the point.")),
    ])

hub_screen_middle = obj("hub_screen_middle", "Middle Monitor",
    "A monitor showing a room of glowing cages.",
    556.5, 174.9, 126.8, 122.7, color="rgba(120,255,200,0.15)", walk_to=False,
    screen_feed={
        "view": "act1_feeding_station",
        "focus": {"x": 0.34, "y": 0.5},   # the Keth-Vari's cage and the dispenser
        "radius": "22%",
        "opacity": 1,
        "filter": "grayscale(1) sepia(1) hue-rotate(130deg) saturate(2.2) brightness(1.05) contrast(1.1)",
        "when": [F("hub_screens_on")],
        "power_on": SCREENS_POWER_ON,
    },
    interactions=[
        I("look", M("Dark too, the glass faintly warm, like a lamp just switched off."), when=[NF("hub_screens_on"), NF("security_locks_overridden")]),
        I("hand", M("The glass is still warm. It won't stay dark much longer."), when=[NF("hub_screens_on"), NF("security_locks_overridden")]),
        I("look", [
            SF("cctv_camera", "act1_feeding_station"),
            M("The feeding room, live. The thing in the cage hasn't moved; it's still watching the door."),
            SF("curator_location_known"),
            SCORE("curator_location_known", 2),
            VIEW("act1_security_cctv"),
        ], when=[F("feeding_station_visited")]),
        I("look", [
            SF("cctv_camera", "act1_feeding_station"),
            M("A room of glowing cages. In the nearest, a lilac-grey shape stands very still, watching the door."),
            SF("curator_location_known"),
            SCORE("curator_location_known", 2),
            VIEW("act1_security_cctv"),
        ]),
        I("hand", [SF("cctv_camera", "act1_feeding_station"), VIEW("act1_security_cctv")]),
        I("talk", M("I say hello to the thing in the cage. On the feed it goes on watching the door.")),
    ])

_COVER = sidecar("hub_cover_open.json")   # scripts/build_hub_cover.py: where the cut-out sits on the painting
hub_cover_open = {
    "id": "hub_cover_open",
    "name": "The override cover, open",
    "description": "The override's clear cover, flipped up.",
    "position": {"x": _COVER["x"], "y": _COVER["y"]},
    "size": {"width": 10, "height": 10},
    "visual": {"color": "transparent", "label": ""},
    "sprite": sprite_file("sprites/hub_cover_open.png", scale=PAINTED, filter=LIT_BY_ITSELF, pass_through=True),
    "initial_state": "default",
    "initially_visible": False,
    "interactions": [],
}

# The override's red cap, cut from the painting (scripts/build_hub_override_cap.py: frame 0 under the shut cover, frame 1
# with it open; position from its sidecar), lit by the engine: sprite.glow pulses red while the override is armed.
_CAP = sidecar("hub_override_cap.json")
hub_override_lit = obj("hub_override_lit", "Emergency Override",
    "The emergency override on the security console.",
    _CAP["x"], _CAP["y"], 52, 76, color="transparent", label="Override",
    sprite=sprite("sprites/hub_override_cap.png", _CAP["frame_width"], _CAP["frame_height"], columns=2, scale=_CAP["scale"],
                  filter=LIT_BY_ITSELF, pass_through=True, frame_when=[{"when": [F("hub_cover_open")], "frame": 1}, {"when": [], "frame": 0}],
                  glow={"color": [255, 40, 30], "radius": 16, "period": 1.0, "brightness": 1.8, "low": 0.3,
                        "when": [F("terminal_unlocked"), NF("security_locks_overridden")]}),
    interactions=[])

# The mark on the cap: the same glyph the unlocked lab terminal pulses (scripts/build_override_glyph.py), pressed into
# the cap's top face. Two placements because the shut-cover and open-cover paintings show the cap at different spots;
# centred by eye on each painting's red top face (its centre in 960x720, measured on in-game shots).
_MARK = sidecar("override_glyph.json")["override_glyph_cap"]
def _cap_mark(oid, cx, cy, width, when):
    s = width / _MARK["frame_width"]
    return prop(oid, "Override Mark", cx, round(cy + _MARK["frame_height"] * s / 2, 1),
                sprite_file("sprites/override_glyph_cap.png", scale=round(s, 4), filter=LIT_BY_ITSELF, pass_through=True),
                visible_when=when, layer="front")   # drawn by bottom edge it would sit under the cap (whose edge is lower)
hub_override_mark_shut = _cap_mark("hub_override_mark_shut", 450.5, 400.5, 15, [NF("hub_cover_open")])
hub_override_mark = _cap_mark("hub_override_mark", 448, 405, 19, [F("hub_cover_open")])

hub_override_button = obj("hub_override_button", "Emergency Override",
    "A big red button in a hazard-striped box on the security console.",
    414, 318, 92, 112, color="transparent", label="Override",
    interactions=[
        I("look", M("A big red button in a hazard-striped box, under a clear cover: a containment override. Not broken, just unarmed. Something elsewhere on the ship's network has to wake it.", voice=VO("sh_override_look")), when=[NF("terminal_unlocked")]),
        I("look", IF([F("hub_cover_open")], [M("It's glowing now. Whatever I did at that lab terminal woke it up. One push and every lock on this deck lets go: the grate in the corridor floor, the cages, and whatever's been waiting behind the doors.", voice=VO("sh_override_armed"))], [
            M("Glowing under its little clear lid now, like it's been expecting me. One push and every lock on this deck lets go: doors, cages, the vent grate, and everything that's been waiting behind them."),
        ]), when=[F("terminal_unlocked"), NF("security_locks_overridden")]),
        I("look", M("The override's dark again. Every lock on the deck is open, thanks to me."), when=[F("security_locks_overridden")]),
        I("hand", [
            M("I flip up the clear cover. Click. Nothing between me and the big red button now. That's never good.", voice=VO("sh_override_cover")),
            SF("hub_cover_open"),
            SHOW("hub_cover_open"),
        ], when=[NF("hub_cover_open")]),
        I("hand", M("I press it. It sinks limply and springs back. It has to be armed from some other system on this deck."), when=[NF("terminal_unlocked")]),
        I("hand", [
            # the deeds at once; then the camera pushes in on the middle monitor, where the cage feed shows the
            # Keth-Vari vanish (the feed is the Feeding Station, live), and pulls back for its goodbye
            SOUND("alarm"),
            SF("security_locks_overridden"),
            SCORE("security_locks_overridden", 5),
            SF("prisoner_freed"),
            SEQ(
                BEAT(M("I press it. A wet click, then heavy thunks across the deck: every lock on this level lets go. Whatever patrols here will notice.", voice=VO("sh_override_press")),
                     ZOOM([620, 236], 1.9, 1.2)),
                # the escape, on the feed: the cage's barrier flares and dies, and a small Keth-Vari bolts across the
                # screen and out of the picture (FEED_ESCAPE below); the real one leaves its cage in the same beat
                BEAT(PLAY_ANIM("feed_barrier_flicker"), wait=1.6),
                BEAT(HIDE("caged_prisoner"), SHOW("prisoner_cage_scratches"), SHOW("feed_keth_runner"),
                     MOVE_OBJ("feed_keth_runner", FEED_RUN, seconds=1.0, facing="right", hide_at_end=True, fade_out=0.25), wait=0.5),
                BEAT(IF([F("feeding_station_visited")], [M("Out like a hare from a hedge. It didn't even look back at its cage.")], [
                         M("Something long-limbed just bolted off that middle screen. I hope I did it a favour."),
                     ]), wait=1.1),
                BEAT(ZOOM([480, 360], 1, 1.4), wait=READ_S("Something long-limbed just bolted off that middle screen. I hope I did it a favour.")),   # once his line is read
                BEAT(IF([INV("act1_security_hub")], [
                    IF([F("promised_freedom")], [M("Kept. Your word, kept. Few ever have. I will not forget the wet one.", style="telepathic", journal=True, voice=VO("keth_kept"))], [
                        IF([F("prisoner_fed")], [M("You fed me, and now you open the door. I will not forget the wet one.", style="telepathic", journal=True, voice=VO("keth_fed_door"))], [
                            M("The door opens. I do not know why you did this, small one. ...Thank you anyway.", style="telepathic", journal=True),
                        ]),
                    ]),
                ]), SF("override_settled"), wait=1.7),   # the override's code shows once this last beat is said
                in_view=False,   # the cage empties on the live feed even if he walks out: the deeds ride the beats
            ),
        ], when=[
            F("terminal_unlocked"),
            NF("security_locks_overridden"),
            HAS("surgical_probe"),
            HAS("containment_key_card"),
        ]),
        I("hand", [
            IF([NHAS("containment_key_card")], [M("My hand hovers. That hatch at the end of the shaft wants a card, and the drawer behind me is full of them.")], [
                M("My hand hovers. That fan on the map. I want something thin and strong to jam it with first."),
            ]),
            M("Once I press this, every hunter on the deck comes running, and I won't get back up here for anything I forgot."),
        ], when=[
            F("terminal_unlocked"),
            NF("security_locks_overridden"),
            ANY(NHAS("surgical_probe"), NHAS("containment_key_card")),
        ]),
        I("hand", M("The button is dark. Every lock is already open."), when=[F("security_locks_overridden")]),
        I("talk", M("\"Big red button,\" I tell it, respectfully. Yellow and black stripes round it: either every species paints danger like a wasp, or someone on this ship has studied us.")),
        I("use_item", M("No slot, no screw. It wants arming, not picking."), item="containment_key_card"),
        I("use_item", M("I tap the clear lid with the scalpel. It isn't locked; it's asleep."), item="surgical_probe"),
    ], look_range=220)

key_card_drawer = obj("key_card_drawer", "Security Drawer",
    "A drawer grown into the wall beside the console, jammed half-open.",
    793, 376, 61, 79, visual={"color": "#3a3a3a", "label": "Drawer", "animation": ""},
    interactions=[
        I("look", M("A drawer grown into the wall, jammed half-open. Inside, bio-organic key cards pulse faintly, each stamped with the same little card-slot symbol.", voice=VO("sh_drawer_look")), when=[NHAS("containment_key_card")]),
        I("look", M("The cards left are a higher clearance. The warning triangle over the drawer could have come off any Earth factory wall. Danger looks the same to everyone."), when=[HAS("containment_key_card")]),
        I("hand", M("I get two fingers into the gap. The drawer's jammed fast on its rails, and the cards sit just past my fingertips. Something thin and stiff could lever it.", voice=VO("sh_drawer_hand")), when=[NHAS("containment_key_card")]),
        I("use_item", [
            M("I slide the scalpel into the gap and lean on it. The drawer's rails give with a wet crack, and it lurches open. A key card pulses like a heartbeat: circuitry in compressed cartilage. Somewhere on this ship there's a slot with this symbol on it.", voice=VO("sh_drawer_pry")),
            ADD("containment_key_card"),
            SF("containment_key_obtained"),
            SCORE("containment_key_obtained", 2),
            ANIM("key_card_drawer"),
        ], item="surgical_probe", when=[NHAS("containment_key_card")]),
        I("use_item", [
            M("I slide the shard into the gap and lean on it. The drawer's rails give with a wet crack, and it lurches open. A key card pulses like a heartbeat: circuitry in compressed cartilage. Somewhere on this ship there's a slot with this symbol on it."),
            ADD("containment_key_card"),
            SF("containment_key_obtained"),
            SCORE("containment_key_obtained", 2),
            ANIM("key_card_drawer"),
        ], item="pod_glass_shard", when=[NHAS("containment_key_card")]),
        I("hand", M("I already have a key card. The rest are too high a clearance for me."), when=[HAS("containment_key_card")]),
        I("talk", M("A faint label over the slot: three glyphs and a clearance level. The lowest tier, if I'm reading it right.")),
        I("move", M("It slides on organic rails but won't come out. It's grown into the wall.")),
    ], look_range=140)

overturned_chair = obj("overturned_chair", "Console Seat",
    "A seat grown out of the deck in front of the console, shaped for a Choir body.",
    219, 388, 189, 164, color="#3a3a2a", label="Chair", hiding_spot=True,
    interactions=[
        I("look", M("A seat grown out of the deck, shaped for a back twice as long as mine. The leather is cracked where something sat and watched for years.")),
        I("hand", M("I sit for a second. The backrest ends somewhere above my head, and the seat tilts me toward the screens. Not built for me. I get up.")),
    ])

nav_act1_security_hub_to_act1_containment_corridor = obj("nav_act1_security_hub_to_act1_containment_corridor", "Back to Corridor",
    "A passage leading to the Containment Corridor.",
    284, 640, 422, 80, color="rgba(70, 130, 180, 0.25)", label="Back",
    interactions=[
        I("look", M("The way back to the Containment Corridor, behind me.")),
        I("move", [
            IF([F("corridor_visited"), NF("cat_petted")], [SHOW("black_cat"), SF("cat_seen")]),
            SF("corridor_visited"),
            IF([F("curator_glimpsed")], [SF("tally_in_hub")]),   # a Tally is in the hub when he comes back (never pops in)
            VIEW("act1_containment_corridor", at={"x": 769, "y": 572, "facing": "left"}),
            M("I step back through the translucent panels into the corridor."),
        ]),
        I("hand", M("I push aside a curtain of dangling neural fibres and step into the corridor.")),
        I("talk", M("I listen at the doorway. Only the corridor's pipes, gurgling at their sixty to the minute.")),
    ])

security_black_cat = obj("security_black_cat", "Black Cat",
    "The black cat, sitting on the security console like it owns the place.",
    660, 412, 60, 70, visible=False, color="rgba(0,0,0,0)", walk_to=False,
    shadow={"offset_x": 0, "offset_y": -1, "opacity": 0.55, "width": 30, "height": 6, "color": "rgba(20,6,6,0.9)"},
    layer="front",
    sprite=sprite_file("sprites/black-cat.png", columns=10, frame_rate=2, scale=0.23),
    interactions=[
        I("look", M("The black cat has followed me and taken the console like it owns the place. Maybe it does. It hasn't blinked at a single alarm.")),
        I("hand", [
            M("It allows exactly one scratch behind the ear. Then, holding my gaze, it pushes a stylus off the console. On purpose."),
            SCORE("cat_followed", 2),
        ]),
        I("talk", M("\"Who's a good alien-ship cat?\" It holds my stare and doesn't blink. I've been judged and found adequate.")),
        I("move", M("I try to shoo it off the console. It flattens its ears and stays.")),
    ])


feed_barrier_flicker = prop("feed_barrier_flicker", "Cage barrier on the feed", *_on_feed(245, 482),
    sprite_file("sprites/feed_barrier_flicker.png", columns=5, frame_rate=8, loop=False, scale=0.29, filter=FEED_GRADE, pass_through=True),
    visible=False, desc="The Keth-Vari's cage barrier on the middle feed, flaring as it dies.", layer="front")   # over the feed (he never reaches that high)

feed_keth_runner = prop("feed_keth_runner", "The Keth-Vari on the feed", *_on_feed(242, 448),
    sprite_file("sprites/caged_prisoner.png", columns=4, frame_rate=10, sequence=[0, 1, 2], scale=round(0.35 * FEED_S, 4), filter=FEED_GRADE, pass_through=True),
    visible=False, desc="The Keth-Vari, small on the middle feed, running.", layer="front")

# ── Tally, the third one (stasis_hold.py has the helpers): by the left wall under the jar window, watching the
# monitors, from his first visit after the Curator glimpse (tally_in_hub, set as he leaves the hub). Gates nothing.
TALLY_HUB_AT = (112, 556)   # its feet, at the back of the floor's left lobe: he walks in front of it
TALLY_HUB_CHOICES = [
    ASK_TALLY("What are you counting now?", TALLY("Drone sweeps since you left your pod: two hundred and six. Things the drone found: none. That column is my favourite.")),
    ASK_TALLY("Shouldn't you report me?", TALLY("Reporting is not counting. Somebody on this ship does the reporting. I have never met them. I assume there is only one.")),
    ASK_TALLY("How many locks on this deck?", [SF("tally_locks_counted"), *TALLY("Sixty-four. All shut. I like them shut. Shut ones hold still.")],
              when=[NF("security_locks_overridden")]),
    TALLY_WRONG("Sixty-five. You missed one.", "tally_hub", *TALLY_HUB_AT, "hub",
                "Recounting. Sixty-one, sixty-two, sixty-three, sixty-f. F. F.",
                "Sixty-four. Please do not touch that red button. I would have to count them all again, open.",
                when=[F("tally_locks_counted"), NF("security_locks_overridden")]),
    ASK_TALLY("How many locks now?", TALLY("Sixty-four, open. I counted them as they went. It was the best minute of my life."),
              when=[F("security_locks_overridden")]),
]

tally_hub = obj("tally_hub", "Cataloguer",
    "A cataloguer by the left wall, as close to the monitors as its legs allow.",
    *TALLY_HUB_AT, 68, 112, walk_to=(150, 600, "left"), visible_when=[F("tally_in_hub")],
    shadow={"offset_x": 0, "offset_y": 3, "opacity": 0.8, "width": 84, "height": 18},
    sprite=sprite_file("sprites/cataloguer_robot.png", columns=4, frame_rate=2, scale=0.2, filter="saturate(0.45) hue-rotate(-20deg) brightness(0.84)"),
    interactions=[
        I("look", M("Another Tally, parked under the window of jars as close to the monitors as its legs allow. Watching the drone go round, I'd bet."), when=[F("tally_named")]),
        I("look", M("A cataloguer like the one in the hold, parked under the window of jars as close to the monitors as its legs allow.")),
        I("talk", TALLY_TALK("hub", "tally_hub", *TALLY_HUB_AT, TALLY_HUB_CHOICES,
                             met=["You again. The hold's camera has been one short since you left. I have watched it a long time. It stays one short."])),
        I("hand", [M("I tap one of its jars."), *TALLY("One tap. Noted.")]),
        I("move", [M("I lean on it. It's heavier than it looks and doesn't budge."), *TALLY("One shove. Noted.")]),
        I("use_item", [M("I hold up my key card."), *TALLY("One key card, lowest clearance. Out of a drawer of thirty-one. Thirty, now. I saw.")],
          item="containment_key_card"),
        I("use_item", [M("I hold up my tag."), *TALLY("Four hundred and twelve. On every list I keep.")], item="specimen_tag"),
    ], fallbacks={"use_item": [
        "I hold up the {item}. The cataloguer says \"One,\" and goes back to its monitors.",
        "The cataloguer counts the {item}. One. It doesn't ask what it's for.",
    ]})

alarm_hunter_security_hub = obj("alarm_hunter_security_hub", "Hunter Drone",
    "A hunter drone, answering the alarm.",
    560, 645, 80, 120, visible=False, color="rgba(200, 60, 60, 0.2)", label="Hunter drone", walk_to=False,
    shadow={"width": 46, "height": 10, "opacity": 0.42, "offset_y": 18, "color": "rgba(34,4,4,0.95)"},
    sprite=sprite_file("sprites/hunter_drone.png", columns=4, frame_rate=4, scale=0.25),
    interactions=[
        I("look", M("It hovers at the console, tasting the air where my hand was.")),
    ])

VIEWS = [act1_security_hub, act1_security_cctv]
OBJECTS = [
    IDLE("hub_lamp", "Green lamp"),
    IDLE("hub_capsule", "Ceiling light"),
    security_console,
    hub_screen_right,
    hub_screen_center,
    hub_screen_middle,
    hub_cover_open,
    hub_override_lit,
    hub_override_mark_shut,
    hub_override_mark,
    hub_override_button,
    key_card_drawer,
    overturned_chair,
    nav_act1_security_hub_to_act1_containment_corridor,
    security_black_cat,
    tally_hub,
    feed_barrier_flicker,
    feed_keth_runner,
    alarm_hunter_security_hub,
]
