"""The ending: the Airlock Bay and Earth (REVAMP.md, section 3, "The ending").

He drops in from the Exit Passage. The key card opens the override panel: the shutters over the great window fold
back and the blast doors open on a Choir harvest drop pod the colony has gnawed loose. Through the window he watches
the siphon beams over Earth go dark, one by one, as the brood eat the Siphon Root he seeded. With a helmet on (the
Keth-Vari's gift, or the suit locker's), he climbs into the pod, the clamps let go, and it falls toward home.

Declared here and written into adventure.json by scripts/build_maze.py. Edit this file, never adventure.json.
"""
from ._kit import *
from ._kit import _SCN
import os

BAY = "act1_airlock_bay"
EARTH = "act1_earth_closeup"
LAUNCH = "act1_earth_launch"
OPEN = ST("airlock_override_panel", "open")
LOCKED = ST("airlock_override_panel", "locked")
HELMET = "emergency_suit_helmet"

def _placed(name, fallback):
    """A cut-out's place from its sidecar (scripts/<name>, written by build_maze_art.py); the fallback only until the
    picture lands, so the other zones can build meanwhile."""
    try:
        return sidecar(name)
    except FileNotFoundError:
        return fallback


def _spr(path, **kw):
    """sprite_file(), with a stand-in picture while a new one hasn't landed yet (build_maze_art.py makes them)."""
    if not os.path.exists(os.path.join(_SCN, path)):
        path = "sprites/airlock_shutters.png"
    return sprite_file(path, **kw)


def _read(text):
    """Seconds to read an unvoiced line (about 15 characters a second, never under 2.5): the gap before the next
    beat while the ending has no voices. When its takes are in, these beats become after_voice=True."""
    return round(max(2.5, len(text) / 15 + 0.8), 1)


def _talk(*lines):
    """Lines said one after another as SEQ beats, each waiting for the one before (its reading time)."""
    beats, prev = [], None
    for m in lines:
        beats.append(BEAT(m, wait=_read(prev["text"])) if prev else BEAT(m))
        prev = m
    return beats, _read(prev["text"])


def IDLE_AIR(name, label):
    """An idle-life loop scripts/maze/idle_airlock.py cut from the bay's painting: a pass-through prop."""
    import json
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "idle_airlock.json")) as f:
        d = json.load(f)[name]
    return prop(f"idle_air_{name}", label, d["x"], d["y"], d["sprite"], desc=f"{label}, part of the painting.")


_DOORS = _placed("airlock_doors_open.json", {"x": 606, "y": 545, "scale": 0.96})   # the open blast doors, the pod behind
_DARK = _placed("earth_dark_overlay.json", {"x": 480, "y": 540, "scale": 0.7})     # the beams gone dark

# ── the bay ───────────────────────────────────────────────────────────────────────────────────────────────────────
airlock_shutters = prop("airlock_shutters", "Window Shutters", 190, 681,
                        sprite_file("sprites/airlock_shutters.png", scale=0.9677, pass_through=True),
                        desc="Armoured shutters closed over the great window.")

airlock_viewport = obj("airlock_viewport", "Great Window", "A window as tall as a house, onto the planet below.",
    16, 42, 296, 529, color="#1a2a4a", label="Window",
    interactions=[
        I("look", [M("Armoured shutters, closed tight over a window as tall as a house. A hair of blue light leaks through the seam. Out there, past the seam, is a lot of blue."),
                   SF("airlock_visited")], when=[NF("earth_revealed")]),
        I("look", [M("Home, through the glass. I want to see it properly, one more time."), VIEW(EARTH)]),
        I("hand", M("Cold armour plate. Through the seam, a hair of blue light. Whatever opens these isn't my hands."), when=[NF("earth_revealed")]),
        I("hand", [M("I put my palm flat on the glass, over the place where home is."), VIEW(EARTH)]),
        I("talk", M("\"Hang on,\" I tell the planet. Ridiculous thing to say to a planet. I mean it anyway.")),
        I("move", M("It's a window in a spaceship. Moving it would be a very short-lived plan.")),
    ])

empty_docking_clamps = obj("empty_docking_clamps", "Empty Docking Clamps",
    "Heavy docking clamps, open and empty. The wear marks outline a hull that looks familiar.",
    683, 0, 264, 192, color="#3a3a3a", label="Clamps",
    interactions=[
        I("look", [M("The wear marks hold a scuffed outline I'd know anywhere: the Outrider was clamped here. Jettisoned, probably. The Choir don't keep getaway ships for specimens."),
                   SOUND("discovery"), SCORE("outrider_gone_known", 2)]),
        I("hand", M("Massive hydraulic clamps. My hands barely fit round the smallest guide rail.")),
        I("talk", M("\"Sorry, old girl,\" I tell the empty clamps. I never did make the last payment on her.")),
        I("move", M("Bolted down with bolts thicker than my wrist. I leave them be.")),
    ])

suit_locker = obj("suit_locker", "Emergency Suit Locker", "A locker of Choir emergency suits, built for the crew.",
    744, 191, 167, 439, state="closed", color="#3a4a3a", label="Locker",
    interactions=[
        I("look", M("A suit locker, cracked open. The suits are Choir-sized. I already have a helmet, the only piece that fits."), when=[HAS(HELMET)]),
        I("look", M("An emergency suit locker by the airlock. The suits are far too big for me. But the helmets...")),
        I("hand", [M("Three massive Choir suits, unwearable for me. But the helmets seal on their own. One might fit, like a bucket on my head."),
                   SS("suit_locker", "open")], when=[ST("suit_locker", "closed")]),
        I("hand", [M("I pull out the smallest helmet. Too big, but the padding adjusts. It'll hold air long enough for a short trip."),
                   ADD(HELMET), SF("emergency_helmet_taken"), SCORE("emergency_helmet_taken", 2),
                   {"type": "equip_item", "item": HELMET}], when=[ST("suit_locker", "open"), NHAS(HELMET)]),
        I("hand", M("Suits for something twice my size. The helmet I've got will do.")),
        I("talk", M("\"Emergency EVA equipment,\" I guess at the faded label. Every airlock in the galaxy says that.")),
        I("move", M("Welded to the bulkhead. Even alien ships have someone whose whole job is welding things to bulkheads.")),
    ])

# The key card opens the panel: the shutters fold back, the blast doors open on the pod, and he looks out.
_OPEN_BEATS, _OPEN_LAST = _talk(
    M("The key card slides home and the panel opens. Two controls are lit: an eye, and a seed. I press both."),
    M("The shutters over the great window fold back like a cathedral door. And the blast doors part on a pod, seed-shaped, its clamps gnawed through to the bone."),
    M("The colony's teeth marks. They knew I'd need a way out before I did."))
OPEN_PANEL = [
    SS("airlock_override_panel", "open"), SF("earth_revealed"), SOUND("pod_clamps"),
    HIDE("airlock_shutters"), SHOW("airlock_doors_open"), SHOW("drop_pod"),
    SEQ(*_OPEN_BEATS, BEAT(VIEW(EARTH), wait=_OPEN_LAST)),
]

airlock_override_panel = obj("airlock_override_panel", "Manual Override Panel",
    "A heavily locked manual override panel for the airlock blast doors.",
    377, 239, 109, 324, state="locked", color="#4a2a2a", label="Override",
    interactions=[
        I("look", M("The panel's open and glowing. The eye and the seed: the window and the pod."), when=[OPEN]),
        I("hand", M("Already open. The controls hum under my fingers, waiting."), when=[OPEN]),
        I("look", M("An override panel under heavy bio-organic locks, with a slot shaped like the Choir's key cards. The same slot as the Security Hub's.")),
        I("hand", M("Heavy bio-organic locks, built against accidental decompression. Bare hands won't do it. That slot wants a key card."), when=[LOCKED]),
        I("use_item", OPEN_PANEL, when=[LOCKED], item="containment_key_card"),
        I("talk", M("\"Come on, come on.\" Its symbols glow politely, which is not the same as helping.")),
        I("move", M("It's part of the airlock frame. I'd have to take the airlock with it.")),
    ])

blast_doors = obj("blast_doors", "Sealed Blast Doors", "Heavy blast doors sealing the airlock.",
    498, 192, 217, 353, color="#2a2a2a", label="Doors",
    interactions=[
        I("look", M("Blast doors to the outer airlock, orange-lit and sealed. Something is parked on the other side: I can hear it ticking as it cools.")),
        I("hand", M("Sealed tight: inches of alloy. The override panel beside them runs these.")),
        I("talk", M("I knock. A hollow knock comes back, from the other side. Just metal settling. Probably.")),
        I("move", M("I push. Several tons of door remain unimpressed.")),
    ], visible_when=[NF("earth_revealed")])

airlock_doors_open = prop("airlock_doors_open", "Open Blast Doors", _DOORS["x"], _DOORS["y"],
                          _spr("sprites/airlock_doors_open.png", scale=_DOORS["scale"], filter=LIT_BY_ITSELF, pass_through=True),
                          visible=False, desc="The blast doors, open on the drop pod.")

WIN_NARRATOR = "He was late home, of course. Dana had warned the cat he would be."

THE_END = WIN(
    "Home Is Down There",
    "The clamps let go and the harvester falls away above me, blind, its Root eaten through. Seven dead marks on my wrist, "
    "and nothing on that ship will ever read them again. I'm going home, the long way down.",
    image="closeups/earth_siphon_dark.webp",
    epilogue=[
        {"when": [HAS("mission_patch")], "text": "Vera Halloran's patch rides in my pocket. Her name gets home, too."},
        {"when": [F("keth_path", "ally"), F("prisoner_freed")], "text": "The Keth-Vari stayed behind, to teach the colony doors."},
        {"when": [HAS("wedding_ring")], "text": "Okafor's ring is on a chain round my neck. Someone has been waiting a long time for it."},
        # the platform narrator closes the book he opened in the lead-in (owner, Dec 19 2026: the Sierra bookend);
        # a caption until audio/voice/harvest_win_narr.mp3 is installed
        {"text": WIN_NARRATOR, "narrator": True, **({"voice": VO("harvest_win_narr")} if VO("harvest_win_narr") else {})},
    ],
)

# The pod: in with a helmet on, and he walks out of the picture into it (the showcase's walk-out), then the launch.
LEAVE = [
    M("I seal the helmet and step through the blast doors. The hatch is shaped for something three times my size. I fit like a seed in a pod."),
    TRAVERSE([(_DOORS["x"], 560), (_DOORS["x"], 520)], seconds=2.2, sprite_set="walk", hide_at_end=True,
             then=[SOUND("pod_clamps"), VIEW(LAUNCH), SOUND("pod_launch"),
                   MOVE_OBJ("launch_pod", [(760, 220), (520, 420), (430, 520)], seconds=4.5, hide_at_end=True, fade_out=0.6,
                            then=[SCORE("act1_complete", 10), SF("act1_complete"), THE_END])]),
]

drop_pod = obj("drop_pod", "Drop Pod", "A Choir harvest drop pod, its clamps gnawed through.",
    528, 215, 170, 290, color="rgba(240,170,80,0.25)", label="Drop Pod", visible=False,
    walk_to={"x": _DOORS["x"], "y": 600},
    interactions=[
        I("look", M("A harvest pod: they fall to a planet, fill up and come back. This one only has to fall. Its clamps are chewed through, and three little Vesk teeth are still stuck in the bone.")),
        I("talk", M("\"One way,\" I tell it. It ticks, cooling. I'll take that as a yes.")),
        I("hand", M("Its hatch is open, but there's no air in there for a body my size. Not without something sealed over my face."), when=[NHAS(HELMET)]),
        I("move", M("Its hatch is open, but there's no air in there for a body my size. Not without something sealed over my face."), when=[NHAS(HELMET)]),
        I("hand", LEAVE),
        I("move", LEAVE),
        I("use_item", LEAVE, item=HELMET),
    ])

nav_airlock_to_exit = EXIT("nav_act1_airlock_bay_to_act1_vent_exit", "Back up the hatch", 860, 40, 100, 120,
    "act1_vent_exit", {"x": 515, "y": 655, "facing": "down"}, arrow="↑",
    look="The hatch I dropped through, up into the Exit Passage.",
    move_then=[M("I climb back up through the hatch into the passage.")])

act1_airlock_bay = {
    "id": BAY, "name": "Airlock Bay", "background_key": BAY, "background_file": "backgrounds/act1_airlock_bay.webp",
    "objects": ["idle_air_door_frame", "idle_air_panel_lamps", "airlock_shutters", "airlock_viewport", "empty_docking_clamps", "suit_locker", "airlock_override_panel",
                "blast_doors", "airlock_doors_open", "drop_pod", "nav_act1_airlock_bay_to_act1_vent_exit"],
    "character": {"x": 336, "y": 634, "facing": "right", "sprite_set": "idle"},
    "walk_area": {**FLOOR(BAY), "depth_scale": {"far_y": 596, "far": 0.95, "near_y": 636, "near": 1.0}},
    "sprite_filter": "brightness(0.85) saturate(0.9)",
    "music": "audio/music/corridors.mp3",
    "ambient_audio": "audio/maze/maze_duct_bed.mp3",
    "enter_sound": "drop",
    "on_enter": [CHECKPOINT("bay", text="the Airlock Bay", no_undo=True)],
    "ambient_lighting": {"lights": [
        light(0.18, 0.4, 0.25, [150, 180, 220], 0.15, 0.1, 0.22, 0),
        light(0.52, 0.45, 0.2, [220, 160, 50], 0.6, 0.3, 0.22, 1),
        light(0.85, 0.45, 0.15, [180, 200, 220], 0.3, 0.2, 0.15, 2)]},
    "lighting_variants": [{"when": [F("earth_revealed")], "lighting": {"lights": [
        light(0.18, 0.45, 0.4, [120, 170, 255], 0.12, 0.15, 0.3, 0),
        light(0.62, 0.55, 0.22, [255, 170, 80], 0.5, 0.3, 0.25, 1)]}}],
    "particles": [{"kind": "drift", "region": [[60, 120], [900, 120], [900, 600], [60, 600]], "count": 8, "angle": 270,
                   "spread": 40, "speed": 4, "sway": 3, "size": [1, 2], "period": [9, 15], "color": [180, 210, 255], "opacity": 0.15}],
    "hints": [
        H("The way out of this ship is in this room. I can feel it.", nudge="Look around: the clamps, the window, the panel."),
        H("The override panel has a slot shaped like the Choir's key cards. I carry one from the Security Hub.", when=[LOCKED],
          nudge="That panel by the doors wants a key."),
        H("The blast doors are open on a pod the colony chewed loose. I need something sealed over my face first: a helmet.",
          when=[OPEN, NHAS(HELMET)], nudge="That pod has no air for me."),
        H("The pod is waiting, and I'm sealed. Time to go home.", when=[OPEN, HAS(HELMET)], nudge="Climb in."),
    ],
}

# ── Earth through the window: the beams go dark ────────────────────────────────────────────────────────────────────
earth_beams_dark = prop("earth_beams_dark", "Dark Siphons", _DARK["x"], _DARK["y"],
                        _spr("sprites/earth_dark_overlay.png", scale=_DARK["scale"], filter=LIT_BY_ITSELF,
                                    pass_through=True, fade_in=2.5),
                        visible=False, desc="The siphon beams, dark.")

earth_closeup_window = obj("earth_closeup_window", "Earth", "Home, and the beams falling on it.", 0, 0, 960, 720,
    color="rgba(0,0,0,0)", label="Earth",
    interactions=[
        I("look", M("North America under thin cloud, evening rolling in. The beams are out. Down there it's an ordinary Tuesday, and it's going to stay one."), when=[F("beams_dark")]),
        I("look", M("North America under thin cloud. Falling toward it from this ship, the siphon beams, drinking.")),
        I("hand", M("Glass between me and home. Not for long.")),
        I("talk", M("\"I'm coming,\" I tell it. \"Put the kettle on.\"")),
        I("move", M("I'd rather go the long way down, in something with a hatch.")),
    ])

_EARTH_1 = "Home. North America under thin cloud, and the siphon beams falling on it from this ship, thin as threads."

act1_earth_closeup = {
    "id": EARTH, "name": "Earth", "background_key": EARTH, "background_file": "closeups/earth_siphon.webp",
    "background_fit": "cover", "back_label": "Back to the bay", "objects": ["earth_beams_dark", "earth_closeup_window"],
    "enter_sound": None, "music": None, "ambient_audio": [],
    "ambient_lighting": {"lights": [light(0.5, 0.18, 0.45, [225, 255, 170], 0.4, 0.4, 0.14),
                                    light(0.5, 0.5, 0.35, [90, 200, 255], 0.12, 0.3, 0.07, 1.2)]},
    "lighting_variants": [{"when": [F("beams_dark")], "lighting": {"lights": [light(0.5, 0.5, 0.4, [90, 170, 255], 0.1, 0.2, 0.08, 1.2)]}}],
    # the first look: the beams die one by one as the brood eat through the Root (seeded in the Core)
    # (in_view=False: the beams die whether or not he stays at the glass, so a step back loses no deed)
    "on_enter": [IF([NF("beams_dark")], [SF("beams_dark"), SCORE("earth_seen", 3), SCORE("beams_dark", 5), SEQ(
        BEAT(M(_EARTH_1), SOUND("sting_earth")),
        BEAT(SOUND("siphon_die"), SHOW("earth_beams_dark"), wait=_read(_EARTH_1)),
        BEAT(M("Then the nearest beam stutters. Goes thin. Goes out. Then the next, and the next, all down the coast."), wait=2.5),
        BEAT(M("Somewhere behind me, deep in the Core, the brood are eating the Root. A parasite, they called them. Best thing that ever lived on this ship."),
             wait=_read("Then the nearest beam stutters. Goes thin. Goes out. Then the next, and the next, all down the coast.")),
        in_view=False,
    )])],
    "hints": [H("Home. The beams are out. Back in the bay, the suit locker and the drop pod: that's my way down.", nudge="Home. Now I just have to get down there.")],
}

# ── the launch: the pod falls toward home, then the card ─────────────────────────────────────────────────────────
launch_pod = prop("launch_pod", "Drop Pod", 760, 220, _spr("sprites/drop_pod_small.png", scale=1.0, filter=LIT_BY_ITSELF),
                  desc="The pod, falling.")

act1_earth_launch = {
    "id": LAUNCH, "name": "Home", "background_key": LAUNCH, "background_file": "closeups/earth_siphon_dark.webp",
    "background_fit": "cover", "objects": ["launch_pod"], "enter_sound": None, "music": None, "ambient_audio": [],
    "ambient_lighting": {"lights": [light(0.5, 0.5, 0.4, [90, 170, 255], 0.1, 0.2, 0.08, 1.2)]},
    # the pod's fall (move_object) and the card are in the walk-out's then (LEAVE), so they run as he arrives here
    "hints": [H("Falling. Home.")],
}

# ── the Keth-Vari's farewell, if it was freed and kind ───────────────────────────────────────────────────────────
EVENTS = [
    {"id": "air_keth_farewell", "one_shot": True,
     "trigger": ALL(INV(BAY), F("keth_path", "ally"), F("prisoner_freed")),
     "effects": [DELAY(2.0, [M("Not with you, small one. The colony has no one who knows doors. I will stay, and teach them.", style="telepathic"),
                             M("Go home. Count your stars.", style="telepathic")])]},
]

VIEWS = [act1_airlock_bay, act1_earth_closeup, act1_earth_launch]
OBJECTS = [IDLE_AIR("door_frame", "Door lights"), IDLE_AIR("panel_lamps", "Panel lamps"), airlock_shutters, airlock_viewport, empty_docking_clamps, suit_locker, airlock_override_panel, blast_doors,
           airlock_doors_open, drop_pod, nav_airlock_to_exit, earth_beams_dark, earth_closeup_window, launch_pod]
ITEMS = []
PATROLS = []
CYCLES = []
METERS = []
PURSUERS = []
PUZZLE_WIDGETS = []
COMBINATIONS = []
ACTIONS = []
