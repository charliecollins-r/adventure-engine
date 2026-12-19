"""The maze, zone 1: the Outer Ducts (REVAMP.md section 3 is the contract: view ids, flags in and out, items, points).

The ship's red duct skin. It teaches one thing before it can kill: the ship breathes fire down its border ducts on a
rhythm, and the colony (the Vesk, whose scratches are everywhere) knows the rhythm.

    The Junction ──E── The Scald Duct (cycle od_scald) ──E── The Collapsed Duct (the Choir access chip)
         │ W                     │ S
    The Gas Chamber        The Lever Room (chip in the plate, pull the lever: od_lever_pulled)
         │ N, through the gas (cycle od_gas, or the helmet), the seal open: od_done → act1_gut_ledge

Proof-friendly (REVAMP.md, design rules): both cycles start in their safe phase (cool, lull), so the soft-lock
search (cycles held on phase 0) sees every crossing open; the first deadly try only warns, the second kills.

Declared here and written into adventure.json by scripts/build_maze.py. Edit this file, never adventure.json. Floors:
FLOOR(view) from scripts/floors.json (build_floor_masks.py) and MAZE_FLOOR(view) from floors_outer.json
(scripts/maze/floors_outer.py). New lines are subtitles until a voice batch (none recorded for this zone yet).
"""
from ._kit import *

HELMET = "emergency_suit_helmet"
CHIP = "choir_access_chip"
JUNCTION, SCALD, LEVER, COLLAPSED, GAS = ("act1_vent_junction", "act1_vent_scald", "act1_vent_lever",
                                          "act1_vent_collapsed", "act1_vent_gas_chamber")
GUT_ENTRY = {"x": 160, "y": 660, "facing": "right"}          # game.py MAZE_ENTRY['gut'] (the lead's)

COOL = {"type": "cycle_is", "cycle": "od_scald", "phase": "cool"}
HISS = {"type": "cycle_is", "cycle": "od_scald", "phase": "hiss"}
LULL = {"type": "cycle_is", "cycle": "od_gas", "phase": "lull"}
SURGE = {"type": "cycle_is", "cycle": "od_gas", "phase": "surge"}

# stand-ins already in the game (audio/vents/, audio/deaths/); declared here too so the zone never leans on the old maze
SOUNDS = {
    "lever": "audio/vents/lever.mp3",
    "cough": "audio/vents/cough.mp3",
    "throat_gulp": "audio/vents/throat_gulp.mp3",
    "surge_roar": "audio/vents/surge_roar.mp3",
    "membrane_tear": "audio/vents/membrane_tear.mp3",
    "vent_scald": "audio/vents/vent_scald.mp3",
}


def IDLE_OD(name, label):
    """An idle-life loop scripts/maze/idle_outer.py cut from the room's painting: a pass-through prop, no interactions."""
    import json, os
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'idle_outer.json')) as f:
        d = json.load(f)[name]
    return prop(f"idle_od_{name}", label, d['x'], d['y'], d['sprite'], desc=f"{label}, part of the painting.")


# ── the zone's hint ladder: where am I in the chain, in his words (hints are last-match: the states don't overlap) ──
CHIP_UNFOUND = [NF("od_chip_taken")]
CHIP_HELD = [HAS(CHIP)]
PLATE_OPEN = [F("od_plate_open"), NF("od_lever_pulled")]
SEAL_OPEN = [F("od_lever_pulled")]


def ladder(**room):
    """The four states of the zone's chain, each a nudge then an answer; a room may say its own words for a state
    (room=dict(state=(nudge, answer)))."""
    base = {
        "unfound": ("The colony's arrows all point east. I should see what they're pointing at.",
                    "East through the Scald Duct, crossing while it's cool, to the dead end past it. Someone died there holding something."),
        "held": ("This chip was made for a Choir lock. I passed a lever with a slot by it.",
                 "The Lever Room, south off the Scald Duct: the chip goes in the lock-plate beside the lever."),
        "plate": ("The plate has let go of the lever.",
                  "In the Lever Room, I put my hand on the lever and pull. It's marked for the gas door, west."),
        "seal": ("A boom, far to the west. A door opening.",
                 "West from the Junction into the Gas Chamber, then north through the gas to the seal. With the helmet I can go any time; without it, in a lull, holding my breath."),
    }
    base.update(room)
    whens = {"unfound": CHIP_UNFOUND, "held": CHIP_HELD, "plate": PLATE_OPEN, "seal": SEAL_OPEN}
    return [H(base[k][1], when=whens[k], nudge=base[k][0]) for k in ("unfound", "held", "plate", "seal")]


# ── ways out ──────────────────────────────────────────────────────────────────────────────────────────────────────
def way(id, label, box, arrow, to, at, look, go_line, talk, look_when=(), then=()):
    """An exit that names where it goes (always open). look_when: [(conditions, line), ...] tried before `look`.
    Hand climbs through as Move does."""
    x, y, w, h = box
    shown = f"{arrow} {label}" if arrow in ("←", "↑", "↓") else f"{label} {arrow}"
    go = [VIEW(to, at=at), *([M(go_line)] if go_line else []), *then]
    inter = [I("look", M(line), when=c) for c, line in look_when]
    inter += [I("look", M(look)), I("move", go), I("hand", go),
              I("talk", M(talk))]
    return {"id": id, "name": label, "description": look, "position": {"x": x, "y": y},
            "size": {"width": w, "height": h}, "visual": {"color": "rgba(100, 130, 200, 0.2)", "label": shown, "nav": True},
            "interactions": inter}


def gated_way(id, label, box, arrow, look, moves, talk, look_when=()):
    """An exit whose Move (and Hand) depends on the moment: moves is [(conditions, effects), ...], first match."""
    x, y, w, h = box
    shown = f"{arrow} {label}" if arrow in ("←", "↑", "↓") else f"{label} {arrow}"
    inter = [I("look", M(line), when=c) for c, line in look_when] + [I("look", M(look))]
    inter += [I("move", eff, when=c) for c, eff in moves]
    inter += [I("hand", eff, when=c) for c, eff in moves]
    inter.append(I("talk", M(talk)))
    return {"id": id, "name": label, "description": look, "position": {"x": x, "y": y},
            "size": {"width": w, "height": h}, "visual": {"color": "rgba(100, 130, 200, 0.2)", "label": shown, "nav": True},
            "interactions": inter}


# ══ The Junction ══════════════════════════════════════════════════════════════════════════════════════════════════════
junction = maze_view(
    JUNCTION, "The Junction", "backgrounds/act1_vent_junction.webp", "outer",
    {"x": 480, "y": 660, "facing": "up"},
    ["idle_od_junction_tube", "idle_od_junction_corner", "od_junction_sign", "od_junction_pipes", "od_junction_to_gas", "od_junction_to_scald", "od_junction_to_shaft"],
    ladder(unfound=("The colony's arrows all point east. I should see what they're pointing at.",
                    "East to the Scald Duct: the right-hand tunnel. Past it, by the arrows, is a dead end someone didn't come back from.")),
    walk_area={**FLOOR(JUNCTION), "depth_scale": {"far_y": 506, "far": 0.78, "near_y": 719, "near": 1.08}},
    ambient_lighting={"lights": [
        light(0.5, 0.9, 0.4, [200, 50, 50], 0.8, 0.05, 0.15),
        light(0.15, 0.5, 0.3, [180, 200, 50], 0.5, 0.06, 0.14),
        light(0.85, 0.5, 0.22, [120, 50, 40], 0.4, 0.04, 0.1),
    ], "flicker": True},
    particles=[
        # the gas tunnel breathes a little yellow into the room; red dust in the draught from the right
        {"kind": "drift", "region": [[110, 250], [300, 250], [330, 560], [120, 560]], "count": 8, "angle": 10,
         "spread": 25, "speed": 5, "sway": 6, "size": [2, 4], "period": [7, 12], "color": [210, 220, 90], "opacity": 0.16},
        {"kind": "drift", "region": [[300, 150], [900, 150], [900, 600], [300, 600]], "count": 8, "angle": 190,
         "spread": 30, "speed": 6, "sway": 4, "size": [1, 2.2], "period": [8, 14], "color": [255, 150, 120], "opacity": 0.16},
    ],
)

od_junction_sign = obj("od_junction_sign", "Scratch-Sign",
    "Claw gouges and arrows cut into the centre wall.",
    400, 225, 175, 245, color="#4a3a2a", label="Scratches", walk_to=(480, 560, "up"),
    interactions=[
        I("look", M("I can read it now: the colony's three-claw mark, the wave under it, a slashed wave, a runner. "
                    "Let the fire pass, then go. Most arrows point east. One old one points west, into the gas: home, for them."),
          when=[F("od_sign_known")]),
        I("look", M("Claw gouges, arrows and a three-clawed mark with a wavy line under it, too deep for any tool. "
                    "Most of the arrows point east, at the dry tunnel."), when=[HAS("ventilation_map")]),
        I("look", M("Claw gouges, arrows and a three-clawed mark with a wavy line under it. Most of the arrows point east.")),
        I("hand", M("I fit my fingers into the gouges. Whoever cut these had more fingers than me, and stronger ones.")),
        I("talk", M("\"Which way?\" I ask the wall. Its arrows have been saying east all along.")),
        U("surgical_probe", M("I scratch a little arrow of my own under theirs. It looks like a child's next to them.")),
    ], look_range=False)

od_junction_pipes = obj("od_junction_pipes", "Overhead Pipes",
    "Pipes branching across the ceiling with the tunnels.",
    100, 20, 760, 70, color="#3a2a2a", label="Pipes",
    interactions=[
        I("look", M("Ceiling pipes branch with the tunnels. The left ones drip yellow; the right ones are scorched black at every joint.")),
        I("hand", M("Out of reach, which, judging by the drips, is the best place for them.")),
        I("talk", M("The pipes gurgle back. I decide that was a yes.")),
    ], look_range=False)

od_junction_to_gas = way("od_junction_to_gas", "To the Gas Chamber", (95, 187, 205, 347), "←",
    GAS, {"x": 480, "y": 690, "facing": "up"},
    "The left tunnel. Yellow haze curls out of it, sharp and chemical: bad air, the skull on my map.",
    "I crawl into the left tunnel. The air turns sour and yellow.",
    "My voice comes back muffled, as if the gas swallowed half of it.",
    look_when=[(SEAL_OPEN, "The gas tunnel. Somewhere past the haze, the seal I opened."),
               ([NHAS(HELMET)], "The left tunnel. Yellow haze curls out of it, sharp and chemical. Without a helmet I'd want good timing in there.")])

od_junction_to_scald = way("od_junction_to_scald", "To the Scald Duct", (670, 187, 220, 347), "→",
    SCALD, {"x": 285, "y": 558, "facing": "right"},   # at the west mouth he crawled out of
    "The right tunnel, dry and scorched, with chunks of duct wall heaped by the mouth. Fire comes through there, and not long ago.",
    "I squeeze into the right tunnel. It opens into a T, both side ducts ringed with soot.",
    "My voice runs off down the right tunnel and doesn't come back. Dry air carries a long way.")

od_junction_to_shaft = way("od_junction_to_shaft", "Back up the shaft", (330, 694, 300, 26), "↓",
    "act1_ventilation_shaft", {"x": 505, "y": 512, "facing": "down"},   # out of the far tunnel mouth he left by
    "The way I came in, back up to the shaft.",
    "I haul myself back up into the shaft.",
    "\"Anyone up there?\" Nobody I'd want to answer.")


# ══ The Scald Duct ════════════════════════════════════════════════════════════════════════════════════════════════════
_SCALD_LIGHT = {"lights": [
    light(0.5, 0.15, 0.35, [210, 50, 40], 0.6, 0.06, 0.16),
    light(0.18, 0.45, 0.25, [120, 40, 30], 0.3, 0.05, 0.1),
    light(0.82, 0.45, 0.25, [120, 40, 30], 0.3, 0.05, 0.1),
], "flicker": True}


def _plus(*extra):
    return {**_SCALD_LIGHT, "lights": [*_SCALD_LIGHT["lights"], *extra]}


scald = maze_view(
    SCALD, "The Scald Duct", "backgrounds/maze/maze_z1_t.webp", "outer",
    {"x": 480, "y": 640, "facing": "up"},
    ["idle_od_scald_tube", "idle_od_scald_corner", "od_scald_scout", "od_scald_ribs", "od_scald_pipes", "od_scald_west", "od_scald_east", "od_scald_to_lever"],
    ladder(unfound=("Fire comes down those side ducts on a rhythm. The pale thing knows when.",
                    "I watch: cool, then a hiss, then fire. I cross the moment the roar dies, when the scout runs. East is the dead end."),
           seal=("The seal is west, past the Junction.",
                 "West out of here while it's cool, then west again at the Junction into the gas, and north to the seal.")),
    walk_area={**MAZE_FLOOR(SCALD), "depth_scale": {"far_y": 506, "far": 0.78, "near_y": 719, "near": 1.08}},
    ambient_lighting=_SCALD_LIGHT,
    # the fire is seen coming: the side ducts glow as they hiss, and blaze while they scald
    lighting_variants=[
        {"when": [{"type": "cycle_is", "cycle": "od_scald", "phase": "scald"}],
         "lighting": _plus(light(0.17, 0.45, 0.33, [255, 140, 40], 2.5, 0.2, 0.6),
                           light(0.83, 0.45, 0.33, [255, 140, 40], 2.5, 0.2, 0.6))},
        {"when": [HISS], "lighting": _plus(light(0.17, 0.45, 0.24, [255, 110, 40], 3.0, 0.5, 0.3),
                                            light(0.83, 0.45, 0.24, [255, 110, 40], 3.0, 0.5, 0.3))},
    ],
    particles=[
        {"kind": "sparks", "region": {"x": 110, "y": 260, "width": 170, "height": 220}, "count": 14, "angle": 0,
         "spread": 25, "speed": 120, "gravity": 40, "period": [0.5, 1.0], "size": [1.5, 3], "color": [255, 170, 70],
         "opacity": 0.85, "when": [{"type": "cycle_is", "cycle": "od_scald", "phase": "scald"}]},
        {"kind": "sparks", "region": {"x": 690, "y": 260, "width": 170, "height": 220}, "count": 14, "angle": 180,
         "spread": 25, "speed": 120, "gravity": 40, "period": [0.5, 1.0], "size": [1.5, 3], "color": [255, 170, 70],
         "opacity": 0.85, "when": [{"type": "cycle_is", "cycle": "od_scald", "phase": "scald"}]},
        {"kind": "drift", "region": [[110, 280], [860, 280], [860, 500], [110, 500]], "count": 8, "angle": 270,
         "spread": 30, "speed": 7, "sway": 5, "size": [2, 4], "period": [4, 8], "color": [230, 200, 180], "opacity": 0.14,
         "when": [HISS]},
    ],
)

# the scout: a pale Vesk that darts across the T each time the fire dies (event od_scout_run); it runs and is gone,
# east one time, west the next. Never clickable (it only shows while it runs).
od_scald_scout = prop("od_scald_scout", "Vesk scout", 215, 510,
    sprite_file("sprites/vesk_scout.png", columns=2, scale=0.17, pass_through=True,
                filter="brightness(0.26) sepia(0.6) saturate(1.3) hue-rotate(-20deg)",
                frame_when=[{"when": [], "frame": 1}]),
    visible=False, desc="A pale many-legged Vesk scout.", initial_state="west", layer="sorted")

_SCALD_DEATH = DIE("Scalded",
    "The ship breathes fire down its border ducts on a rhythm, and you crawled into its exhale. "
    "Wait for the roar to die, then cross while it's cool: when the scout runs, you run.",
    sound="audio/vents/vent_scald.mp3")


def scald_moves(to, at, go_line):
    """Crossing a side duct: cool goes, a hiss holds him back, the first scald only singes, the second kills."""
    return [
        ([COOL], [VIEW(to, at=at), M(go_line)]),
        ([HISS], [M("The duct's hissing like a kettle. Fire's coming. I wait for it to pass.")]),
        ([NF("od_scald_warned")], [M("I lean in and the fire's breath hits my face. I throw myself back, eyebrows smoking. "
                                     "Not in the fire, then: after it."), SF("od_scald_warned"), CUE("flash")]),
        ([], [M("I go anyway. The duct fills with light."), _SCALD_DEATH]),
    ]


od_scald_west = gated_way("od_scald_west", "To the Junction", (100, 180, 190, 320), "←",
    "The west duct, back to the Junction. Its mouth is ringed with soot, like a chimney's.",
    scald_moves(JUNCTION, {"x": 690, "y": 545, "facing": "left"}, "I scramble through the west duct while it's cool, back to the Junction."),
    "I call down the west duct. The soot swallows it.",
    look_when=[([HISS], "The west duct is hissing. Any second now it'll breathe fire."),
               ([F("od_sign_known")], "The west duct, back to the Junction. The colony knows the trick: the fire passes, then you go.")])

od_scald_east = gated_way("od_scald_east", "To the Collapsed Duct", (690, 180, 180, 320), "→",
    "The east duct. Past the soot, the arrows on the Junction wall said: someone's down there.",
    scald_moves(COLLAPSED, {"x": 495, "y": 690, "facing": "up"}, "I scramble down the east duct while it's cool. It ends in a heap of fallen ceiling."),
    "\"Hello?\" Down the east duct, nobody's been answering for a long time.",
    look_when=[([HISS], "The east duct is hissing. Any second now it'll breathe fire."),
               ([F("od_chip_taken")], "The east duct, to the dead end and its skeleton.")])

od_scald_to_lever = way("od_scald_to_lever", "To the Lever Room", (300, 694, 360, 26), "↓",
    LEVER, {"x": 480, "y": 680, "facing": "up"},
    "The T's stem: a short duct south, out of the fire's way.",
    "I duck into the short duct south. A dead end, with one thing in it.",
    "My voice stops short down there. A small room.",
    look_when=[([F("od_lever_pulled")], "The short duct south, to the lever I pulled.")])

od_scald_ribs = obj("od_scald_ribs", "Scorched Ribs",
    "The back wall's ribs, scorched black at the tips.",
    300, 165, 395, 330, color="#4a2a1a", label="Ribs",
    interactions=[
        I("look", M("The ribs are scorched black at the tips, and the soot fans out from both side ducts. Fire comes through here, and often.")),
        I("hand", M("Still warm. Like a stove somebody forgot to switch off.")),
        I("talk", M("\"Easy,\" I tell the wall. It ticks as it cools.")),
    ], look_range=False)

od_scald_pipes = obj("od_scald_pipes", "Floor Pipes",
    "Pipes coming out of the side ducts along the floor.",
    150, 545, 150, 175, color="#3a2a2a", label="Pipes",
    interactions=[
        I("look", M("The pipes come out of the side ducts blistered in rings: one ring, I'd guess, for every scald.")),
        I("hand", M("Hot. I take my hand back before the pipe can keep it.")),
        I("talk", M("I tap the pipe. It pings, like an oven tray.")),
        U("stasis_fluid_vial", M("Pouring stasis fluid on a hot pipe would make a nice cloud and fix nothing.")),
    ], look_range=False)


# ══ The Lever Room ════════════════════════════════════════════════════════════════════════════════════════════════════
_LEVER_LIGHT = {"lights": [
    light(0.5, 0.15, 0.35, [210, 50, 40], 0.6, 0.06, 0.16),
    light(0.5, 0.5, 0.12, [200, 40, 30], 0.8, 0.15, 0.22),      # the lever's warning light, red
], "flicker": True}

lever_room = maze_view(
    LEVER, "The Lever Room", "backgrounds/maze/maze_z1_deadend.webp", "outer",
    {"x": 480, "y": 680, "facing": "up"},
    ["idle_od_lever_tube", "idle_od_lever_corner", "od_lever", "od_lever_ribs", "od_lever_back"],
    ladder(),
    walk_area={**MAZE_FLOOR(LEVER), "depth_scale": {"far_y": 506, "far": 0.78, "near_y": 719, "near": 1.08}},
    ambient_lighting=_LEVER_LIGHT,
    lighting_variants=[
        {"when": [F("od_lever_pulled")], "lighting": {**_LEVER_LIGHT, "lights": [
            _LEVER_LIGHT["lights"][0], light(0.5, 0.5, 0.16, [255, 170, 40], 0.5, 0.1, 0.35)]}},
        {"when": [F("od_plate_open")], "lighting": {**_LEVER_LIGHT, "lights": [
            *_LEVER_LIGHT["lights"], light(0.5, 0.7, 0.08, [120, 220, 200], 1.2, 0.25, 0.4)]}},   # the chip glowing in its slot
    ],
)

od_lever = obj("od_lever", "Quarantine Lever", "A heavy Choir lever on a corroded bronze plate.",
    480, 492, 74, 200, color="#6a4a2a", label="Lever", walk_to=(425, 545, "right"),
    sprite=sprite_file("sprites/lever.png", columns=2, scale=0.21, filter="brightness(0.75) sepia(0.3)",
                       frame_when=[{"when": [F("od_lever_pulled")], "frame": 1}, {"when": [], "frame": 0}]),
    interactions=[
        I("look", M("The lever is down, its light amber. Far to the west, the Gas Chamber's quarantine seal is open."),
          when=[F("od_lever_pulled")]),
        I("look", M("The lock-plate has let go of the pivot, the chip glowing in its slot. The light's still red. \"GAS DOOR - WEST.\""),
          when=[F("od_plate_open")]),
        I("look", M("A heavy lever, its light dull red. A Choir lock-plate grips its pivot, with a slot the size of a playing card. "
                    "Scratched beside it in human letters: \"GAS DOOR - WEST\".")),
        I("hand", [M("It's down. The seal is open."), SOUND("lever")], when=[F("od_lever_pulled")]),
        I("hand", [M("I hang my weight on the lever. It grinds down, the light turns amber, and far to the west something heavy unlocks with a boom."),
                   SF("od_lever_pulled"), SOUND("lever"), CUE("shake"), SCORE("od_lever_pulled", 2)],
          when=[F("od_plate_open")]),
        I("hand", [M("I hang on it. It doesn't move a hair: the lock-plate holds its pivot in a bronze fist."), SOUND("lever")]),
        U(CHIP, [M("The chip slides into the slot and lights up. The plate ticks, warms, and its claws pull back off the pivot."),
                 REM(CHIP), SF("od_plate_open"), SOUND("discovery"), SCORE("od_plate_open", 1)],
          when=[NF("od_plate_open")]),
        U("containment_key_card", M("Wrong lock. The key card's for doors humans were meant to open; this slot wants something Choir.")),
        U("surgical_probe", M("I pick at the slot with the probe. The plate doesn't even notice.")),
        U("pod_glass_shard", M("I try to lever the plate with the shard. The shard loses.")),
        I("talk", M("\"Come on, old girl.\" Levers like being asked nicely. This one has standards.")),
    ], look_range=False)

od_lever_ribs = obj("od_lever_ribs", "Ribbed Walls", "A dead end of ribs around the lever.",
    40, 150, 250, 380, color="#4a2a1a", label="Ribs",
    interactions=[
        I("look", M("A dead end of ribs with one lever in the middle. Somebody grew this whole room just to hold a switch.")),
        I("hand", M("Smooth and cool. The fire never comes in here; the soot stops at the door.")),
        I("talk", M("\"Hello?\" A small room, a small echo.")),
    ], look_range=False)

od_lever_back = way("od_lever_back", "Back to the Scald Duct", (300, 694, 360, 26), "↓",
    SCALD, {"x": 480, "y": 650, "facing": "up"},
    "The short duct back to the T.",
    "I crawl back into the T, out of the fire's line.",
    "I listen up the duct. Hiss, roar, quiet. Hiss, roar, quiet.")


# ══ The Collapsed Duct ════════════════════════════════════════════════════════════════════════════════════════════════
collapsed = maze_view(
    COLLAPSED, "The Collapsed Duct", "backgrounds/act1_vent_collapsed.webp", "outer",
    {"x": 495, "y": 690, "facing": "up"},
    ["idle_od_collapsed_slate", "idle_od_collapsed_lamp", "od_collapse_scratches", "od_collapse_rubble", "od_skeleton", "od_collapse_back"],
    ladder(),
    walk_area={**FLOOR(COLLAPSED), "depth_scale": {"far_y": 588, "far": 0.95, "near_y": 719, "near": 1.1}},
    ambient_lighting={"lights": [
        light(0.68, 0.45, 0.3, [100, 170, 230], 0.3, 0.06, 0.16),     # the engineer's slate
        light(0.3, 0.8, 0.2, [200, 50, 50], 0.0, 0.0, 0.08),
    ], "flicker": True},
)

od_skeleton = obj("od_skeleton", "Choir Engineer", "A skeleton too big for a human, propped on the rubble.",
    515, 160, 285, 480, color="#8a8a9a", label="Skeleton", walk_to=(545, 700, "right"),
    interactions=[
        I("look", M("A skeleton too big for a human, propped on the rubble: Choir crew, running from its own ship. "
                    "It died reading a glowing slate, and a crystal chip is plugged into the slate's side."),
          when=[NF("od_chip_taken")]),
        I("look", M("Choir crew, running from its own ship. Its slate still glows with words in claw-marks. I can't read them; it couldn't send them.")),
        I("hand", [M("I ease the chip out of the slate's side. A Choir access chip, warm as a pebble in the sun. Sorry, friend."),
                   ADD(CHIP), SF("od_chip_taken"), SOUND("discovery"), SCORE("od_chip_taken", 2)],
          when=[NF("od_chip_taken")]),
        I("hand", M("I leave it its slate. It's been reading it a long time.")),
        I("talk", M("\"You were getting out too,\" I tell it. \"Thanks for the chip. I'll use it better.\""), when=[F("od_chip_taken")]),
        I("talk", M("\"You were getting out too,\" I tell it. Its slate glows on, saying something to nobody.")),
        U("wedding_ring", M("Okafor's ring stays with me. This one had its own people, somewhere.")),
    ], look_range=False)

od_collapse_scratches = obj("od_collapse_scratches", "Last Scratches", "Long scratches on the duct wall.",
    110, 200, 110, 240, color="#4a3a2a", label="Scratches",
    interactions=[
        I("look", [M("Cut by a long Choir finger: the colony's three-claw mark, a wave under it, the wave slashed through, a little runner. "
                     "Wait out the fire, then run. It learned the colony's way past the scald, and then the ceiling came down."),
                   SF("od_sign_known")]),
        I("talk", M("\"Wait, then run,\" I read aloud. Good advice, from someone who ran out of both.")),
    ], look_range=False)

od_collapse_rubble = obj("od_collapse_rubble", "Collapsed Rubble", "Fallen ceiling, grown over.",
    300, 100, 240, 440, color="#4a3a3a", label="Rubble",
    interactions=[
        I("look", M("The ceiling came down long ago, and the ship grew over the rubble like scar tissue. No getting through.")),
        I("hand", M("I push. The growth has fused it all into one lump. Sealed for good.")),
        I("move", M("I shove the rubble. One pebble moves. The rest stays collapsed.")),
        I("talk", M("My voice comes back flat off the rubble. Nothing beyond.")),
        U("grappling_line", M("There's nothing up there to hook but more rubble, and it'd like to come down on me.")),
    ], look_range=False)

od_collapse_back = way("od_collapse_back", "Back to the Scald Duct", (380, 696, 220, 24), "↓",
    SCALD, {"x": 685, "y": 558, "facing": "left"},   # at the east mouth
    "The duct back to the T, and its fire.",
    "I crawl back up the east duct to the T, quick, between breaths of fire.",
    "From back there: hiss, roar, quiet. I count it out loud. Nine, ten...")


# ══ The Gas Chamber ═══════════════════════════════════════════════════════════════════════════════════════════════════
_GAS_LIGHT = {"lights": [
    light(0.22, 0.42, 0.45, [180, 200, 50], 0.3, 0.08, 0.18),
    light(0.55, 0.35, 0.35, [150, 180, 30], 0.5, 0.05, 0.14),
    light(0.5, 0.9, 0.3, [200, 50, 50], 0.0, 0.0, 0.1),
], "flicker": True}

gas = maze_view(
    GAS, "The Gas Chamber", "backgrounds/maze/maze_gas_chamber.webp", "outer",
    {"x": 480, "y": 690, "facing": "up"},
    ["idle_od_gas_left", "idle_od_gas_right", "od_gas_pipe", "od_gas_vesk", "od_gas_skeleton", "od_gas_seal", "od_gas_back"],
    ladder(plate=("The seal at the far end is shut. Its lever is somewhere east.",
                  "The Lever Room, south off the Scald Duct: the lever is free now, and I pull it."),
           seal=("The pipe breathes: thick, then thin.",
                 "Through the gas to the seal, north: in the helmet any time; without it I wait for the pipe to suck back and the haze to thin, then run.")),
    walk_area={**FLOOR(GAS), "depth_scale": {"far_y": 486, "far": 0.8, "near_y": 719, "near": 1.08}},
    ambient_lighting=_GAS_LIGHT,
    lighting_variants=[{"when": [SURGE], "lighting": {**_GAS_LIGHT, "lights": [
        *_GAS_LIGHT["lights"], light(0.4, 0.45, 0.6, [200, 220, 60], 1.5, 0.15, 0.35)]}}],
    particles=[
        {"kind": "drift", "region": [[200, 180], [700, 180], [700, 560], [200, 560]], "count": 22, "angle": 0,
         "spread": 40, "speed": 14, "sway": 10, "size": [4, 9], "period": [3, 6], "color": [215, 225, 80], "opacity": 0.28,
         "when": [SURGE]},
        {"kind": "drift", "region": [[200, 220], [650, 220], [650, 520], [200, 520]], "count": 8, "angle": 180,
         "spread": 30, "speed": 6, "sway": 6, "size": [3, 6], "period": [6, 10], "color": [215, 225, 80], "opacity": 0.14,
         "when": [LULL]},
    ],
)

od_gas_pipe = obj("od_gas_pipe", "Cracked Pipe", "A fleshy pipe split open, breathing gas.",
    120, 130, 160, 430, color="#5a6a2a", label="Pipe",
    interactions=[
        I("look", M("A fleshy pipe split open like a wound. It breathes the gas out in pulses: thick, then it sucks back and the haze thins.")),
        I("hand", M("Through the glove: hot, wet, alive. Nothing I can patch."), when=[HAS(HELMET)]),
        I("hand", M("I reach for it and jerk back. The gas burns the skin on my wrist.")),
        I("talk", M("\"You're leaking,\" I tell it. It knows.")),
        U("nutrient_paste_tube", M("Plug a wound that size with paste? It'd take a factory.")),
    ], look_range=False)

od_gas_vesk = obj("od_gas_vesk", "Dead Vesk", "Pale many-legged bodies curled on the floor.",
    380, 450, 200, 220, color="#8a8a7a", label="Dead Vesk",
    interactions=[
        I("look", M("Three pale many-legged bodies, curled where the gas caught them, bigger nearer the seal. Trying to get home, or get out.")),
        I("hand", M("Soft and cold through the glove. Whoever made this gas made it for them.")),
        I("talk", M("Nothing answers. Far off behind the walls, something breathes in.")),
    ], look_range=False)

od_gas_skeleton = obj("od_gas_skeleton", "Yellowed Skeleton", "A skeleton slumped against the tunnel wall.",
    590, 390, 240, 310, color="#8a8a4a", label="Skeleton",
    interactions=[
        I("look", M("Choir crew, by the size, stained yellow and sitting where the gas caught it. It was heading for the seal too.")),
        I("hand", M("Its bones are slick with the gas. I wipe my glove on the wall."), when=[HAS(HELMET)]),
        I("hand", M("I lean in and the gas bites my eyes. It can keep its secrets.")),
        I("talk", M("\"You almost made it,\" I tell it. Almost is the cruel part.")),
    ], look_range=False)


def _cross(line, *first):
    """Through the gas and the open seal into the Gut: the zone is done, the Gut's checkpoint set."""
    return [*first, VIEW("act1_gut_ledge", at=GUT_ENTRY), M(line),
            M("The colony's membrane clings across the far side of the seal, stretches, and spits me out on a ledge. "
              "Above, a sky of breathing ribs. Below, a city."),
            SOUND("membrane_tear"), SF("od_done"), SCORE("od_gas_crossed", 2), ZONE_CHECKPOINT("gut")]


od_gas_seal = gated_way("od_gas_seal", "The seal", (410, 250, 140, 200), "↑",
    "At the far end, through the haze: a Choir quarantine seal, riveted bronze, shut.",
    [
        ([NF("od_lever_pulled")], [M("I'd be running through gas to a locked door. The seal's shut; its release must be somewhere else in the ducts.")]),
        ([HAS(HELMET)], _cross("The visor seals and I push through the gas, past the curled bodies, to the open seal.")),
        ([LULL], _cross("I gulp the last clean air, hold it, and run through the thinning haze, past the curled bodies, through the seal. ...And breathe.",
                        SOUND("cough"))),
        ([NF("od_gas_warned")], [M("Not now: the pipe is heaving it out thick. I'll wait for it to suck back, then run."), SF("od_gas_warned")]),
        ([], [M("I hold my breath and plunge into the thick of it. My eyes stream. My throat closes..."),
              DIE("Toxic Death", "You ran into the surge. A held breath lasts about nine seconds; the surge lasts longer. "
                                 "Wait until the pipe sucks back and the haze thins, then run.", sound="audio/deaths/gas.mp3")]),
    ],
    "\"Anyone home?\" Past the seal, something wet answers with a slow breath.",
    look_when=[([F("od_lever_pulled"), HAS(HELMET)], "The seal at the far end stands open. In the helmet, the gas is just weather."),
               ([F("od_lever_pulled")], "The seal at the far end stands open. A pale, wet skin is stretched across the gap beyond. "
                                        "When the pipe sucks back, the haze thins enough to run for it.")])

od_gas_back = way("od_gas_back", "Back to the Junction", (380, 696, 200, 24), "↓",
    JUNCTION, {"x": 250, "y": 545, "facing": "right"},   # out of the gas tunnel's mouth, on the left
    "The tunnel back the way I came. Cleaner air that way.",
    "I back out of the gas into the Junction. The air clears as I crawl.",
    "\"In a lull, holding my breath. Or in a helmet. Preferably a helmet.\"")


# ══ declarations ══════════════════════════════════════════════════════════════════════════════════════════════════════
VIEWS = [junction, scald, lever_room, collapsed, gas]
OBJECTS = [
    *(IDLE_OD(n, "Ceiling tube") for n in ("junction_tube", "junction_corner", "scald_tube", "scald_corner", "lever_tube",
                                           "lever_corner", "gas_left", "gas_right")),
    IDLE_OD("collapsed_slate", "The engineer's slate"), IDLE_OD("collapsed_lamp", "Wall lamp"),
    od_junction_sign, od_junction_pipes, od_junction_to_gas, od_junction_to_scald, od_junction_to_shaft,
    od_scald_scout, od_scald_ribs, od_scald_pipes, od_scald_west, od_scald_east, od_scald_to_lever,
    od_lever, od_lever_ribs, od_lever_back,
    od_collapse_scratches, od_collapse_rubble, od_skeleton, od_collapse_back,
    od_gas_pipe, od_gas_vesk, od_gas_skeleton, od_gas_seal, od_gas_back,
]

ITEMS = [
    item(CHIP, "Choir Access Chip", "A warm crystal chip from a Choir engineer's slate. It opens Choir locks.",
         "A crystal chip the size of a playing card, warm, a Choir glyph sunk in it. It wants a Choir lock, not a human one.",
         icon_file="items/choir_access_chip.png",
         fallback=["The chip wants a Choir lock. {Object} isn't one."]),
]

CYCLES = [
    # the scald: cool first (so a crossing is open on phase 0), then the warning hiss, then the fire
    {"id": "od_scald", "views": [SCALD], "phases": [
        {"id": "cool", "seconds": 9},
        {"id": "hiss", "seconds": 4, "sound": "purge_warning", "message": "The side ducts start to hiss."},
        {"id": "scald", "seconds": 3, "sound": "purge_roar"},
    ]},
    # the gas: a lull first, then the surge
    {"id": "od_gas", "views": [GAS], "phases": [
        {"id": "lull", "seconds": 8, "sound": "throat_gulp", "message": "The pipe sucks back with a wet gasp. The haze thins."},
        {"id": "surge", "seconds": 5, "sound": "surge_roar", "message": "The pipe heaves. The gas rolls out thick again."},
    ]},
]

EVENTS = [
    # the shaft's "eye in the grate", in the old maze's words (vent_story_v6.py's v6_choir_eye), now the zone's
    {"id": "od_choir_eye", "one_shot": True,
     "trigger": ALL(INV("act1_ventilation_shaft"), F("alarm_hunters_out")),
     "effects": [CLOSEUP("closeups/maze_choir_eye.webp"), SOUND("curator"),
                 {"type": "sequence", "in_view": True, "beats": [
                     {"effects": [M("The grate above goes dark. A vast wet eye fills it.")]},
                     {"wait": 3, "effects": [M("A voice like a chord answers from the grate.")]},
                     {"wait": 3, "effects": [M("Let the walls have it.", speaker="Curator")]},
                     {"wait": 3, "effects": [M("The clicking upstairs stops. They've left me to the vents.")]}]}]},
    # each time the fire dies with him in the T, the scout darts across (east one time, west the next): go when it goes.
    # time_after 0 keeps the trigger read on every clock step.
    {"id": "od_scout_run",
     "trigger": ALL(INV(SCALD), COOL, AFTER(0)),
     "effects": [
         SHOW("od_scald_scout"),
         IF([ST("od_scald_scout", "west")],
            [MOVE_OBJ("od_scald_scout", [(260, 508), (480, 522), (700, 508), (815, 498)], seconds=1.6, facing="right",
                      hide_at_end=True, fade_out=0.25), SS("od_scald_scout", "east")],
            [MOVE_OBJ("od_scald_scout", [(700, 508), (480, 522), (260, 508), (145, 498)], seconds=1.6, facing="left",
                      hide_at_end=True, fade_out=0.25), SS("od_scald_scout", "west")]),
         IF([NF("od_scout_seen")],
            [M("A pale many-legged thing shoots out of one side duct and into the other, the moment the roar dies. It knows the rhythm."),
             SF("od_scout_seen")]),
     ]},
]

PATROLS = []
METERS = []
PURSUERS = []
PUZZLE_WIDGETS = []
COMBINATIONS = []
ACTIONS = []      # setting.actions (player actions shown on the HUD)
