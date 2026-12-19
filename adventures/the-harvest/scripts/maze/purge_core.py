"""The maze: the Purge Core, zone 3 (REVAMP.md section 3 is the contract: view ids, flags in and out, items, points).

The orange furnace at the heart of the ship. Teaches: thin, hot air (count your breaths), and the Curator is under
the grates. He comes through the Heart Valve as the colony's kin with the Queen's gifts (lung_sac, call_stone,
queen_egg, hollowed_tag), and leaves through the Exit Passage's hatch into the Airlock Bay.

    act1_core_duct    The Core Duct (+): W the office grate, E the Cache, N the Purge Heart. Breath starts here.
    act1_core_office  Over the Curator's Office: the pursuer's strike view; Earth's seven marks on its chart; the
                      call-stone knocked on the bars sends the Curator after the colony (core_curator_away).
    act1_core_cache   The Cache, and its vault (act1_core_vault, a sub-view): the Choir multitool, behind a membrane
                      the Curator listens at until it is called away.
    act1_core_heart   The Purge Heart: the multitool jammed in the drive stops the blades (core_heart_jammed).
    act1_core_root    The Siphon Root: the Queen's egg hatches on it and the brood eat the nerve (core_root_seeded).
    act1_vent_exit    The Exit Passage: the hatch down into the Airlock Bay (the checkpoint cleared, core_done).

The breath meter only ever recovers him where he stands (a fade, a line, three breaths); the Curator's first reach
misses, the second kills (the zone's checkpoint restarts at the Core Duct).

Declared here and written into adventure.json by scripts/build_maze.py. Edit this file, never adventure.json.
"""
import os
from ._kit import *
from ._kit import _SCN

DUCT, OFFICE, CACHE, VAULT = "act1_core_duct", "act1_core_office", "act1_core_cache", "act1_core_vault"
HEART, ROOT, EXIT_V, BAY = "act1_core_heart", "act1_core_root", "act1_vent_exit", "act1_airlock_bay"
IN_CORE = F("in_core")
JAMMED, SEEDED, AWAY = F("core_heart_jammed"), F("core_root_seeded"), F("core_curator_away")
BREATH, SAC, STONE, CURATOR = "core_breath", "core_lungsac", "core_callstone", "core_curator"


def _art(path):
    """A picture package A makes (scripts/build_maze_art.py), or None until it lands."""
    return path if os.path.exists(os.path.join(_SCN, path)) else None


ROOT_PAINTING = _art("backgrounds/maze/maze_siphon_root.webp") or "backgrounds/maze/source/maze_seam.webp"   # stand-in: the seam
SWARM = _art("sprites/brood_swarm.png")
JAMMED_ART = _art("sprites/multitool_jammed.png")
MULTITOOL_ICON = _art("items/choir_multitool.png")

SOUNDS = {
    "core_hum": "audio/vents/curator_hum.mp3",
    "core_knock": "audio/vents/colony_knock.mp3",
    "core_heart_stop": "audio/vents/bellows_stop.mp3",
    "core_cough": "audio/vents/cough.mp3",
    "core_heartbeat": "audio/vents/heartbeat.mp3",
    "core_squeeze": "audio/vents/breath_long.mp3",
}


def MADD(meter, amount):
    return {"type": "meter_add", "meter": meter, "amount": amount}


def MSET(meter, value="max"):
    return {"type": "meter_set", "meter": meter, "value": "max"} if value == "max" else {"type": "meter_set", "meter": meter, "amount": value}


def ABOVE(meter, n):
    return {"type": "meter_above", "meter": meter, "threshold": n}


def BELOW(meter, n):
    return {"type": "meter_below", "meter": meter, "threshold": n}


HUM = {"type": "pursuer_near", "pursuer": CURATOR, "threshold": 1}
DIVERT = {"type": "pursuer_divert", "pursuer": CURATOR, "amount": 6}
CORE_DEPTH = {"far_y": 520, "far": 0.85, "near_y": 719, "near": 1.1}


def LIFE(name, label, **extra):
    """An idle-life loop cut from the room's painting by idle_purge_core.py: a pass-through prop, no interactions."""
    d = sidecar("maze/idle_purge_core.json")[name]
    return prop(f"idle_core_{name}", label, d["x"], d["y"], d["sprite"], desc=f"{label}, part of the painting.", **extra)


IDLE = [LIFE("duct_lamp", "Strip light"), LIFE("duct_lamp_r", "Strip light"), LIFE("cache_lamp", "Strip light"),
        LIFE("cache_lamp_l", "Strip light"),
        LIFE("heart_red_l", "Warning light", visible_when=[NF("core_heart_jammed")]),
        LIFE("heart_red_r", "Warning light", visible_when=[NF("core_heart_jammed")]),
        LIFE("root_pulse", "The Root's pulse", visible_when=[NF("core_root_seeded")]),
        LIFE("root_stutter", "The Root's pulse, stuttering", visible_when=[SEEDED]),
        LIFE("root_lamp", "Strip light"), LIFE("exit_strip", "Strip light"), LIFE("exit_strip_l", "Strip light")]


def idle(*names):
    return [f"idle_core_{n}" for n in names]


# ── the Core's hint ladder, shared by its walking rooms (the LAST hint that holds wins; the general one first) ───────
def core_hints(*own):
    return [
        H("I'm the colony's kin now, and I promised the Queen her egg goes on the Siphon Root. The Root is somewhere past the Purge Heart, north.",
          nudge="I should look around the Core Duct: west, east and north."),
        H("Vera said the Curator's multitool would jam the Heart, and it's kept in the Cache, east. But something hums under the floor. The grate to the west looks down on it.",
          nudge="The hum comes from the west duct. I should see what's under that grate.", when=[NF("core_office_seen")]),
        H("The Curator listens under the Cache. The Queen's call-stone makes the colony knock far off: I knock it on the office grate, and it goes hunting them.",
          nudge="I need the Curator busy somewhere else.", when=[F("core_office_seen"), NF("core_curator_away")]),
        H("The Curator's off chasing the knocks. The multitool is in the Cache's vault, east, through the membrane.",
          nudge="Now's my chance at the Cache.", when=[AWAY, NHAS("choir_multitool"), NF("core_heart_jammed")]),
        H("The multitool goes in the Purge Heart's drive, on the right wall, where muscle meets axle.",
          nudge="The Purge Heart is north of the Core Duct.", when=[HAS("choir_multitool")]),
        H("The blades are stopped. Past them, north, is the Siphon Root. The Queen's egg goes on it.",
          nudge="North, past the Heart.", when=[JAMMED, NF("core_root_seeded")]),
        H("The Root is seeded. The hatch out is in the Exit Passage, past the Root.",
          nudge="On past the Root.", when=[SEEDED]),
        *own,
        H("I'm nearly out of air. Squeeze the lung-sac (the button by my items), or find the cold leak by the Root.",
          nudge="My chest is burning.", when=[IN_CORE, BELOW(BREATH, 3)]),
        H("That hum under the grate: it's right below me. I get out now, or knock the call-stone on the bars.",
          nudge="Something's under the grate.", when=[HUM, {"type": "view_is", "view": OFFICE}]),   # it strikes only through the office grate
    ]


# ── meters, the lung-sac, the call-stone, the Curator ───────────────────────────────────────────────────────────────
METERS = [
    {"id": BREATH, "label": "Breath", "max": 6, "cost_per_move": 1, "active_when": [IN_CORE], "color": "#ff9a4a",
     "warnings": [{"at": 2, "message": "My chest burns. Two breaths left in me, maybe. The lung-sac.", "sound": "core_cough"},
                  {"at": 1, "sound": "core_heartbeat"}],
     "on_empty": [CUE("fade_to_black", seconds=1.0, hold=1.2),
                  M("The edges of the world go grey, then black. I come to face down on the hot metal, mouth to a seam of "
                    "cooler air, three breaths' worth. Next time I squeeze the lung-sac before the grey comes."),
                  MSET(BREATH, 3)]},
    {"id": SAC, "label": "Lung-sac", "max": 4, "initial": 4, "active_when": [HAS("lung_sac")],
     "visible_when": [HAS("lung_sac"), IN_CORE], "color": "#c8e07a"},
    {"id": STONE, "label": "Call-stone", "max": 2, "initial": 2, "active_when": [HAS("call_stone")],
     "visible_when": [HAS("call_stone"), IN_CORE], "color": "#d9c3a0"},
]

ACTIONS = [
    {"id": "core_squeeze", "label": "Squeeze sac", "title": "Breathe from the Queen's lung-sac",
     "when": [IN_CORE, HAS("lung_sac"), ABOVE(SAC, 0), BELOW(BREATH, 6)],
     "effects": [{"type": "meter_transfer", "meter": SAC, "to": BREATH}, SOUND("core_squeeze"),
                 M("I squeeze the lung-sac and gulp what it gives. Warm, and it tastes of her chamber, but it's air.")]},
]

PURSUERS = [{
    "id": CURATOR, "name": "The Curator", "when": [IN_CORE],
    "zone": [DUCT, OFFICE, CACHE, HEART, ROOT], "strike_views": [OFFICE],
    "start_distance": 4, "reset_distance": 3, "strike_seconds": 5,
    "hum_sound": "core_hum", "hum_message": "A low hum comes up through the bars, right under me. It knows I'm here.",
    "lost_message": "The hum wanders off along the wall.",
    "on_strike": [IF([NF("core_curator_reached")],
                     [SF("core_curator_reached"), CUE("shake"), SOUND("core_hum"),
                      M("Three long fingers come up through the bars, an inch from my face. I throw myself back off the "
                        "grate and they close on air. Next time I won't wait for the hum to finish."),
                      {"type": "pursuer_reset", "pursuer": CURATOR}],
                     [DIE("Collected", "The Curator lifted you through the grate like a specimen off a shelf. When the hum "
                                       "starts under the office grate, crawl out at once, or knock the call-stone on the "
                                       "bars to send it after the colony.")])],
}]

EVENTS = [
    {"id": "core_arrival", "one_shot": True, "trigger": INV(DUCT),
     "effects": [SF("in_core"), MSET(BREATH), {"type": "pursuer_reset", "pursuer": CURATOR}]},
    # the words in their own event, so nothing a password reads is set beside a staged moment
    {"id": "core_arrival_words", "one_shot": True, "trigger": INV(DUCT),
     "effects": [SOUND("valve_squelch"),
                 SEQ(BEAT(M("The valve squeezes shut behind me. Heat like an open oven, and air so thin I have to work "
                            "for every breath. Count them, Vera said. I'm counting.")),
                     BEAT(SOUND("core_hum"), M("And under the floor, somewhere west, something hums as it works."),
                          wait=8.5))]},
]

# ── items ─────────────────────────────────────────────────────────────────────────────────────────────────────────
ITEMS = [
    item("choir_multitool", "Choir Multitool",
         "A Choir maintenance tool from the Curator's vault: a long bone-handled rod with folding prongs.",
         "Long, strong, made for hands three times mine. The prongs fold out like fingers. Jammed in the right place, "
         "this would stop almost anything.",
         **({"icon_file": MULTITOOL_ICON} if MULTITOOL_ICON else {"icon": "tool"})),
]

# ── lighting ──────────────────────────────────────────────────────────────────────────────────────────────────────
FURNACE = {"lights": [light(0.5, 0.18, 0.55, [255, 120, 40], 0.5, 0.2, 0.14), light(0.5, 0.75, 0.4, [255, 90, 30], 0.3, 0.15, 0.1)],
           "flicker": False}
HEART_STROBE = {"lights": [light(0.5, 0.35, 0.6, [255, 40, 40], 2.4, 0.5, 0.22), light(0.5, 0.85, 0.3, [180, 40, 40], 0.4, 0.1, 0.1)],
                "flicker": True}
HEART_EMBER = {"lights": [light(0.5, 0.4, 0.55, [200, 70, 30], 0.15, 0.08, 0.12), light(0.5, 0.85, 0.3, [120, 40, 30], 0, 0, 0.08)],
               "flicker": False}
ROOT_PULSE = {"lights": [light(0.5, 0.42, 0.35, [150, 220, 255], 1.6, 0.45, 0.22), light(0.5, 0.2, 0.5, [255, 120, 40], 0.4, 0.15, 0.1)],
              "flicker": False}
ROOT_STUTTER = {"lights": [light(0.5, 0.42, 0.3, [150, 220, 255], 3.2, 0.7, 0.12), light(0.5, 0.2, 0.5, [255, 120, 40], 0.4, 0.15, 0.1)],
                "flicker": True}
OFFICE_LAMP = {"lights": [light(0.55, 0.25, 0.3, [140, 210, 255], 0.3, 0.08, 0.14), light(0.12, 0.1, 0.3, [255, 120, 40], 0.5, 0.2, 0.1)],
               "flicker": False}


# ── the Core Duct ─────────────────────────────────────────────────────────────────────────────────────────────────
OBJECTS = [
    *IDLE,
    EXIT("core_to_office", "To the grate over the Curator's office", 80, 190, 210, 290, OFFICE, None, arrow="←",
         look="The west duct runs out over the Curator's office. The humming comes from down there."),
    EXIT("core_to_cache", "To the Cache", 670, 190, 210, 290, CACHE, {"x": 480, "y": 690, "facing": "up"}, arrow="→",
         look="The east duct: the Cache, where the Curator keeps what it takes. Vera said the multitool is in there."),
    EXIT("core_to_heart", "To the Purge Heart", 400, 220, 160, 250, HEART, {"x": 480, "y": 690, "facing": "up"}, arrow="↑",
         look="North, a cooler green throat, and past it the roar of the Purge Heart."),
    obj("core_duct_lamps", "Strip lights", "Cracked strip lights glowing furnace-orange.", 60, 10, 840, 150,
        [I("look", M("Strip lights along the ribs, cracked and glowing like stove coils. The Choir light their furnace like a corridor.")),
         I("hand", M("I hold my hand near one. That's as close as I get.")),
         I("talk", M("\"Lovely place,\" I tell nobody. My voice comes out thin. Saving my breath."))]),
    obj("core_duct_pipes", "Pipe elbows", "Hot pipe elbows sweating at the joints.", 160, 560, 150, 160,
        [I("look", M("Pipes, sweating heat at the joints. Heat runs through them toward the Heart.")),
         I("hand", M("Hot enough to brand me. I leave them be."))]),
]

DUCT_VIEW = maze_view(DUCT, "The Core Duct", "backgrounds/maze/maze_z3_cross.webp", "core",
                      {"x": 480, "y": 660, "facing": "up"},
                      ["core_to_office", "core_to_cache", "core_to_heart", "core_duct_lamps", "core_duct_pipes", *idle("duct_lamp", "duct_lamp_r")],
                      core_hints(), walk_area={**MAZE_FLOOR(DUCT), "depth_scale": CORE_DEPTH},
                      ambient_lighting=FURNACE)

# ── over the Curator's office (no floor: he lies on the grate, looking down) ─────────────────────────────────────
OBJECTS += [
    obj("core_office_grate", "The office grate", "Bars over the Curator's office, far below.", 270, 70, 420, 580,
        [I("look", [SEQ(BEAT(M("Far below the bars: a pale crescent desk under a lamp, tubes in a rack, screens, a chair "
                                "built for something tall. The chair is empty and still turning."),
                              SF("core_office_seen"), SCORE("core_office_seen", 2), SOUND("core_hum")),
                         BEAT(M("On the screens, a blue world, and beside it seven marks with three crossed through. The "
                                "same seven as on my tag. That's Earth's schedule, and it's on a desk."),
                              wait=9))], when=[NF("core_office_seen")]),
         I("look", M("The empty chair, the lamp, the screens with Earth's seven marks. The hum comes and goes under the floor."),
           when=[NF("core_curator_away")]),
         I("look", M("The office below, empty. Far off, the colony is still knocking, and the hum has gone after them.")),
         U("call_stone", SEQ(BEAT(SOUND("core_knock"), DIVERT, MADD(STONE, -1), SF("core_curator_away"),
                                  SCORE("core_curator_away", 2),
                                  M("I knock the call-stone on the bars: long, short, long, the colony's greeting. A "
                                    "breath later the walls answer, far off toward the Gut. A hundred Vesk, knocking at once.")),
                             BEAT(M("Under me the hum stops, turns, and goes after them. The Curator's off hunting the "
                                    "colony. The Cache is mine for a while."), wait=10)),
           when=[NF("core_curator_away")]),
         U("call_stone", [SOUND("core_knock"), DIVERT, MADD(STONE, -1),
                          M("Another knock on the bars, another answer far off. The hum swings away again.")],
           when=[ABOVE(STONE, 0)]),
         U("call_stone", M("The call-stone only wheezes now. Its breathing holes have gone dry.")),
         I("hand", M("The bars are hot and solid. I'm not going down there, and I'd rather it didn't come up.")),
         I("talk", M("I keep very, very quiet.")),
         I("move", M("Through the bars? Into its office? No."))]),
    EXIT("core_office_back", "Back to the Core Duct", 20, 600, 220, 110, DUCT, {"x": 280, "y": 550, "facing": "right"},
         arrow="↓", look="Back along the duct to the crossing."),
]

OFFICE_VIEW = maze_view(OFFICE, "Over the Curator's Office", "backgrounds/maze/maze_grate_office.webp", "core", {},
                        ["core_office_grate", "core_office_back"],
                        core_hints(),
                        ambient_lighting=OFFICE_LAMP)
del OFFICE_VIEW["character"]

# ── the Cache and its vault ───────────────────────────────────────────────────────────────────────────────────────
OBJECTS += [
    obj("core_cache_membrane", "The membrane", "A skin stretched over an arch; shelves blur behind it.", 390, 210, 190, 280,
        [I("look", M("A membrane stretched over an arch, and through it, shelves: long tools, jars. The Curator's "
                     "vault."), when=[NF("core_curator_away")]),
         I("look", M("The vault's membrane. With the Curator off chasing knocks, nothing is listening.")),
         I("move", [VIEW(VAULT), M("I part the membrane and slip through.")], when=[AWAY]),
         I("hand", [VIEW(VAULT), M("I part the membrane and slip through.")], when=[AWAY]),
         I("move", [SF("core_vault_tried"), SOUND("core_hum"),
                    M("I touch the membrane and the hum under the floor stops. Listens. Starts again, closer. It's right "
                      "below this room. It would hear me lift a thing in there. I need it busy somewhere else.")]),
         I("hand", [SF("core_vault_tried"), SOUND("core_hum"),
                    M("I touch the membrane and the hum under the floor stops. Listens. Starts again, closer. It's right "
                      "below this room. It would hear me lift a thing in there. I need it busy somewhere else.")]),
         I("talk", M("I don't say a word. Down there, someone's listening."))]),
    obj("core_cache_cracks", "Glowing seams", "The walls split with heat, glowing.", 20, 170, 260, 330,
        [I("look", M("The walls are split with heat, and the splits glow like a stove's coils. The furnace is close.")),
         I("hand", M("Not on your life."))]),
    EXIT("core_cache_back", "Back to the Core Duct", 0, 600, 200, 110, DUCT, {"x": 685, "y": 550, "facing": "left"},
         arrow="←", look="Back west to the crossing."),
]

CACHE_VIEW = maze_view(CACHE, "The Cache", "backgrounds/maze/maze_cache.webp", "core", {"x": 480, "y": 690, "facing": "up"},
                       ["core_cache_membrane", "core_cache_cracks", "core_cache_back", *idle("cache_lamp", "cache_lamp_l")],
                       core_hints(H("The Curator is listening right under the Cache. The call-stone, knocked on the office grate, sends it off.",
                                    nudge="It hears me in here.", when=[F("core_vault_tried"), NF("core_curator_away")])),
                       walk_area={**MAZE_FLOOR(CACHE), "depth_scale": CORE_DEPTH}, ambient_lighting=FURNACE)

_TOOL_PROP = []
if MULTITOOL_ICON:
    OBJECTS.append(prop("core_multitool_shown", "Choir multitool", 480, 300,
                        sprite_file(MULTITOOL_ICON, scale=110 / 256, pass_through=True, filter=LIT_BY_ITSELF),
                        visible=True))
    _TOOL_PROP = ["core_multitool_shown"]

OBJECTS += [
    obj("core_multitool", "The pedestal", "A pedestal at the end of the vault.", 420, 260, 120, 270,
        [I("look", M("On the pedestal, set out like a relic: a long bone-handled tool with folding prongs. Long and "
                     "strong. Vera's multitool."), when=[NF("core_multitool_taken")]),
         I("look", M("An empty pedestal. Its prize is in my pocket.")),
         I("hand", [ADD("choir_multitool"), *[HIDE(p) for p in _TOOL_PROP], SF("core_multitool_taken"),
                    SCORE("core_multitool_taken", 3),
                    M("I lift it off the pedestal. Heavy, warm, made for hands three times mine. If anything can jam "
                      "the Heart, it's this.")], when=[NF("core_multitool_taken")]),
         I("hand", M("Nothing left on it but the dust where the tool lay.")),
         I("talk", M("\"Thank you for your donation,\" I tell the pedestal."))]),
    obj("core_outrider_arm", "A robot arm", "A mechanical arm on the lowest shelf, cables hanging.", 50, 440, 260, 210,
        [I("look", [M("A robot arm torn off at the shoulder, cables hanging. I know that paint. It's the Outrider's "
                      "manipulator arm. My ship. It kept a piece of my ship on a shelf."),
                    SCORE("core_outrider_arm", 1, bonus=True)]),
         I("hand", M("I rest my hand on the wrist joint. I changed that bearing myself, in March. It's going home with me in my head, not my pocket."))]),
    obj("core_trophies", "Trophies", "Shelves of idols, masks, shells and a skull.", 650, 40, 310, 640,
        [I("look", M("Masks, idols, a shell set with jewels, a skull with too few teeth. Each one from a world the Choir "
                     "ate. There's an empty bracket at the end of the row. Earth would get a shelf too.")),
         I("hand", M("I don't touch them. They're somebody's dead."))]),
    obj("core_stuffed_vesk", "The pale specimen", "A pale many-legged creature, stuffed, on a shelf.", 710, 330, 120, 90,
        [I("look", M("A pale many-legged thing, stuffed and mounted. A Vesk, from before, when they had a world of "
                     "their own and grew to the size of a cat.")),
         I("hand", M("I leave it be. The Queen would want it back, not handled."))]),
]

VAULT_VIEW = {"id": VAULT, "name": "The Cache's Vault", "background_key": VAULT,
              "background_file": "backgrounds/maze/maze_cache_vault.webp", "back_label": "The Cache",
              "objects": ["core_multitool", *_TOOL_PROP, "core_outrider_arm", "core_trophies", "core_stuffed_vesk"],
              "hints": [H("The multitool is on the pedestal.", when=[NF("core_multitool_taken")]),
                        H("I have the multitool. Back out to the Purge Heart, north of the crossing.", when=[F("core_multitool_taken")])],
              "ambient_audio": ZONES["core"]["ambient_audio"], "music": ZONES["core"]["music"], "enter_sound": "crawl",
              "ambient_lighting": FURNACE}

# ── the Purge Heart ───────────────────────────────────────────────────────────────────────────────────────────────
OBJECTS += [
    obj("core_heart_fan", "The Purge Heart", "A fan as big as a house, its blades a blur.", 300, 90, 360, 470,
        [I("look", M("The Purge Heart: a fan as big as a house, five blades turning so fast they blur, gas lashed to its "
                     "frame. Every purge in the ship blows from here. The drive is on the right wall, where muscle meets "
                     "axle."), when=[NF("core_heart_jammed")]),
         I("look", M("The blades stand still, the multitool locked in the drive. Behind them, the gap north to the Root.")),
         I("move", [VIEW(ROOT, at=(480, 690)), M("I squeeze between two still blades and through the gap behind them.")],
           when=[JAMMED]),
         I("hand", [VIEW(ROOT, at=(480, 690)), M("I squeeze between two still blades and through the gap behind them.")],
           when=[JAMMED]),
         I("move", [SF("core_blades_warned"), CUE("shake"),
                    M("I lean toward the blades and the wind nearly takes my face off. Through that, I'd come out the "
                      "other side in slices. The drive first.")], when=[NF("core_blades_warned")]),
         I("move", DIE("Through the Blades", "You tried to crawl between the Purge Heart's blades while they turned. Jam "
                                             "the drive on the right wall first, with something long and strong, where "
                                             "muscle meets axle.")),
         I("hand", M("Not with my hands. Not while it turns."), when=[NF("core_heart_jammed")]),
         I("talk", M("\"Stop,\" I tell it. It doesn't."), when=[NF("core_heart_jammed")]),
         I("talk", M("\"Thank you,\" I tell it. Quiet, for once."))], walk_to=(480, 600, "up")),
    obj("core_heart_drive", "The drive", "A knot of muscle round a steel axle, clenching.", 740, 200, 170, 300,
        [I("look", M("The drive: a knot of muscle round a steel axle, clenching with every turn of the blades. Where "
                     "muscle meets axle, Vera said."), when=[NF("core_heart_jammed")]),
         I("look", M("The multitool's prongs are locked in the muscle. It clenches on them and can't let go.")),
         U("choir_multitool", SEQ(
             BEAT(REM("choir_multitool"), SF("core_heart_jammed"), SCORE("core_heart_jammed", 5), SOUND("core_heart_stop"),
                  CUE("shake"), M("I ram the multitool in where muscle meets axle and open its prongs. The muscle clenches "
                                  "on it and can't let go.")),
             BEAT(M("The blades shudder, slow, and grind to a stop. The red strobing sinks to an ember glow, and "
                    "everywhere in the walls the roaring goes quiet."), wait=7),
             BEAT(M("Behind the still blades: a gap, north. Toward the Root."), wait=8)),
           when=[NF("core_heart_jammed")]),
         U("surgical_probe", [SF("core_drive_tried"), M("I jab the scalpel in where muscle meets axle. The blade bends like tinfoil and springs "
                               "out. Too short, too soft. I need something long and strong.")], when=[NF("core_heart_jammed")]),
         I("hand", [SF("core_drive_tried"), CUE("shake"), M("I grab for the axle and the muscle bucks me off. My palms sting. Not with my hands, "
                                    "then.")], when=[NF("core_heart_jammed")]),
         I("hand", M("It's locked tight. I'm not touching that multitool again.")),
         I("talk", M("I hold my breath near it. I have none to spare anyway."))],
        walk_to=(555, 640, "right"),
        fallbacks={"use_item": "I try the {item} where muscle meets axle. The muscle spits it back out. It wants a longer, stronger thing."}),
    obj("core_heart_tanks", "Gas tanks", "Rusted tanks lashed to the frame, venting yellow.", 90, 340, 240, 270,
        [I("look", M("Gas tanks lashed to the Heart's frame, venting yellow. This is what turns a duct into a grave.")),
         I("hand", M("I'm not touching anything that leaks yellow."))]),
    EXIT("core_heart_back", "Back to the Core Duct", 0, 600, 200, 110, DUCT, {"x": 480, "y": 560, "facing": "down"},
         arrow="↓", look="South, back to the crossing."),
]
if JAMMED_ART:
    OBJECTS.append(prop("core_multitool_jammed", "The jammed multitool", 840, 370,
                        {k: v for k, v in sheet(JAMMED_ART, root=_SCN, pass_through=True, filter="brightness(0.62) sepia(0.4) saturate(1.2)").items() if k != "note"},
                        visible_when=[JAMMED]))

HEART_VIEW = maze_view(HEART, "The Purge Heart", "backgrounds/maze/maze_purge_heart.webp", "core",
                       {"x": 480, "y": 690, "facing": "up"},
                       ["core_heart_fan", "core_heart_drive", "core_heart_tanks", "core_heart_back", *idle("heart_red_l", "heart_red_r"),
                        *(["core_multitool_jammed"] if JAMMED_ART else [])],
                       core_hints(H("Not with my hands, not with the scalpel. The Curator's multitool, from the Cache's vault.",
                                    nudge="The drive needs something long and strong.",
                                    when=[F("core_drive_tried"), NHAS("choir_multitool"), NF("core_heart_jammed")])),
                       walk_area={**MAZE_FLOOR(HEART), "depth_scale": CORE_DEPTH},
                       ambient_lighting=HEART_STROBE, ambient_audio="audio/maze/maze_heart_bed.mp3",
                       lighting_variants=[{"when": [JAMMED], "lighting": HEART_EMBER}])

# ── the Siphon Root ───────────────────────────────────────────────────────────────────────────────────────────────
SWARM_SPRITE = (lambda d: {k: v for k, v in d.items() if k != "note"})(sheet(SWARM, root=_SCN, pass_through=True, filter="brightness(0.8) sepia(0.25)") if SWARM else
                sprite_file("sprites/vesk_larvae.png", columns=4, rows=1, frame_rate=3, scale=0.32, pass_through=True))
OBJECTS += [
    obj("core_root_trunk", "The Siphon Root", "A nerve as thick as a house, running out through the crack.", 410, 170, 170, 400,
        [I("look", M("The Siphon Root: a nerve as thick as a house, running out through the crack into space. Light "
                     "pulses along it, outward, toward the beams. Each pulse is a mouthful of Earth."),
           when=[NF("core_root_seeded")]),
         I("look", M("The brood are eating into the Root. The pulses stumble, catch, and stumble.")),
         U("queen_egg", SEQ(
             BEAT(REM("queen_egg"), SF("core_root_seeded"), SCORE("core_root_seeded", 5), SOUND("vesk_chitter_2"),
                  M("I press the Queen's egg into a fold of the nerve. It's warm. Then it splits.")),
             BEAT(SOUND("vesk_chitter_3"), CUE("shake"),
                  M("The brood pour out of it, hundreds of them, and sink their jaws into the Root."), wait=6),
             BEAT(SOUND("siphon_die"), M("The light running out along the nerve stumbles. Catches. Stumbles again. Out "
                                         "past that crack, the beams over Earth are starving."), wait=5.5)),
           when=[NF("core_root_seeded")]),
         I("hand", M("It throbs under my palm, hot as a fever, quick as a pulse."),
           when=[NF("core_root_seeded")]),
         I("hand", M("The brood shift over my hand and go back to eating. Kin.")),
         I("talk", M("\"Hold on,\" I tell the brood. They're busy.")),
         I("move", M("It's the size of a house. I'm not moving it. A lot of small mouths are going to eat it."))],
        walk_to=(400, 640, "right")),
    obj("core_root_leak", "The cold leak", "Frost round the edges of the crack, and cold air whistling in.", 330, 180, 80, 320,
        [I("look", M("Frost round the edges of the crack. Cold air, real air, whistling in.")),
         I("hand", [MSET(BREATH), MSET(SAC),
                    M("I put my face to the frost and breathe. Cold enough to hurt, the best air I've had in my life. I "
                      "hold the lung-sac to it until it fattens.")]),
         I("talk", M("I just breathe."))], walk_to=(360, 590, "left")),
    prop("core_root_swarm", "The brood", 492, 565, SWARM_SPRITE, visible_when=[SEEDED]),
    EXIT("core_root_back", "Back to the Purge Heart", 0, 600, 200, 110, HEART, {"x": 480, "y": 650, "facing": "down"},   # back out of the still fan, facing the room
         arrow="↓", look="South, back through the still blades."),
    EXIT("core_root_on", "To the Exit Passage", 820, 200, 140, 380, EXIT_V, {"x": 650, "y": 690, "facing": "left"},
         arrow="→", look="A side duct, and a smell of cold metal: the passage to the hatch.",
         when=[SEEDED], blocked="Not yet. I promised her the egg goes on the Root."),
]

ROOT_VIEW = maze_view(ROOT, "The Siphon Root", ROOT_PAINTING, "core", {"x": 480, "y": 690, "facing": "up"},
                      ["core_root_trunk", "core_root_leak", "core_root_swarm", "core_root_back", "core_root_on",
                       *idle("root_pulse", "root_stutter", "root_lamp")],
                      core_hints(H("The Queen's egg goes on the Root.", nudge="I made her a promise.",
                                   when=[HAS("queen_egg")])),
                      walk_area={**MAZE_FLOOR(ROOT), "depth_scale": CORE_DEPTH},
                      ambient_lighting=ROOT_PULSE, lighting_variants=[{"when": [SEEDED], "lighting": ROOT_STUTTER}],
                      on_enter=[MSET(BREATH)])

# ── the Exit Passage ──────────────────────────────────────────────────────────────────────────────────────────────
OBJECTS += [
    obj("core_exit_hatch", "The hatch", "A hatch in the floor, lit gold from below.", 320, 410, 390, 220,
        [I("look", M("A hatch in the floor, and under it, lit gold: docking clamps, a bay. The Airlock Bay. Out.")),
         I("move", [{"type": "clear_checkpoint"}, SF("in_core", ""), SF("core_done"), SCORE("core_done", 2),
                    VIEW(BAY, at={"x": 800, "y": 620, "facing": "left"}),   # under the ceiling hatch he dropped from, at the right
                    M("I lower myself through the hatch, hang by my fingers, and drop.")]),
         I("hand", [{"type": "clear_checkpoint"}, SF("in_core", ""), SF("core_done"), SCORE("core_done", 2),
                    VIEW(BAY, at={"x": 800, "y": 620, "facing": "left"}),   # under the ceiling hatch he dropped from, at the right
                    M("I lower myself through the hatch, hang by my fingers, and drop.")]),
         I("talk", M("I listen at the hatch. Cold air, and the hum of a ship that isn't alive."))],
        walk_to=(515, 680, "up")),
    obj("core_exit_crack", "The hole in the hull", "Stars through a crack in the hull.", 150, 60, 180, 330,
        [I("look", M("A crack in the hull, and stars through it. Earth must be just round the curve.")),
         I("hand", M("Cold enough to burn. I keep my hand."))]),
    EXIT("core_exit_back", "Back to the Siphon Root", 600, 100, 140, 170, ROOT, {"x": 650, "y": 565, "facing": "left"},
         arrow="↑", look="Back up the passage to the Root."),
]

EXIT_VIEW = maze_view(EXIT_V, "The Exit Passage", "backgrounds/act1_vent_exit.webp", "core",
                      {"x": 650, "y": 690, "facing": "left"},
                      ["core_exit_hatch", "core_exit_crack", "core_exit_back", *idle("exit_strip", "exit_strip_l")],
                      core_hints(),
                      walk_area=FLOOR(EXIT_V),
                      ambient_lighting={"lights": [light(0.24, 0.3, 0.4, [100, 150, 220], 0.2, 0.03, 0.15),
                                                   light(0.52, 0.73, 0.3, [200, 180, 150], 0, 0, 0.1)]})

VIEWS = [DUCT_VIEW, OFFICE_VIEW, CACHE_VIEW, VAULT_VIEW, HEART_VIEW, ROOT_VIEW, EXIT_VIEW]
PATROLS = []
CYCLES = []
PUZZLE_WIDGETS = []
COMBINATIONS = []
