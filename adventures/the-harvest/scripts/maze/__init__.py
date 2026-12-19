"""The Harvest's vent maze (REVAMP.md, section 3): three zones and the ending, one module each, written into
adventure.json by scripts/build_maze.py after the first floor. Each module declares plain schema dicts with
tools/advkit's helpers (see _kit.py).

    outer_ducts.py  the Outer Ducts (zone 1): the Junction, the Scald Duct, the Lever Room, the Collapsed Duct, the Gas Chamber
    gut.py          the Gut (zone 2): the colony, Vera, the Archivist, the Queen, the Heart Valve
    purge_core.py   the Purge Core (zone 3): the Core Duct, the Curator's grate, the Cache, the Purge Heart, the Siphon Root, the Exit Passage
    airlock.py      the ending: the Airlock Bay and Earth
"""
from . import _kit, outer_ducts, gut, purge_core, airlock

ZONES = [outer_ducts, gut, purge_core, airlock]


def _all(name):
    return [x for z in ZONES for x in getattr(z, name, [])]


VIEWS, OBJECTS, ITEMS, EVENTS = _all("VIEWS"), _all("OBJECTS"), _all("ITEMS"), _all("EVENTS")
PATROLS, CYCLES, METERS, PURSUERS = _all("PATROLS"), _all("CYCLES"), _all("METERS"), _all("PURSUERS")
PUZZLE_WIDGETS, COMBINATIONS, ACTIONS = _all("PUZZLE_WIDGETS"), _all("COMBINATIONS"), _all("ACTIONS")
SOUNDS = dict(_kit.SOUNDS)
for z in ZONES:
    SOUNDS.update(getattr(z, "SOUNDS", {}))

# What the v6 maze owned (build_vent_maze_v6.py + vent_story_v6.py), removed before the new maze is placed.
OLD_VIEW_PREFIXES = ("act1_v6_",)
OLD_VIEWS = ("act1_vent_junction", "act1_vent_gas_chamber", "act1_vent_fan_room", "act1_vent_collapsed", "act1_vent_exit",
             "act1_airlock_bay", "act1_earth_closeup")
OLD_ID_PREFIXES = ("v6_",)
OLD_METERS = ("breath", "lungsac", "callstone", "race")
OLD_ITEMS = ("crew_datapad", "choir_access_chip", "lung_sac", "call_stone", "hollowed_tag", "queen_egg", "claw_ring", "mission_patch", "choir_multitool")
