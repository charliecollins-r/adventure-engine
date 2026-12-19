"""The Harvest's first floor (Act 1 upstairs), room by room: the source of truth for these views, their objects, and
the items, combinations, events, patrols and keypad in shared.py. scripts/build_first_floor.py writes them into
adventure.json in place (each entry where it already sits, so the file's order and the other entries never move).

opening.py is the opening (the spacewalk, the panel, the abduction cutscene, the wake-up), assembled with the rooms;
the maze and the ending are scripts/maze/ (build_maze.py).
"""
from . import opening, stasis_hold, containment_corridor, processing_lab, security_hub, feeding_station, morgue, specimen_archive, ventilation_shaft, shared, game

ROOMS = [stasis_hold, containment_corridor, processing_lab, security_hub, feeding_station, morgue, specimen_archive, ventilation_shaft]
VIEWS = opening.VIEWS + [v for r in ROOMS for v in r.VIEWS]
OBJECTS = opening.OBJECTS + [o for r in ROOMS for o in r.OBJECTS]
ITEMS, COMBINATIONS, EVENTS, PATROLS, PUZZLE_WIDGETS = (shared.ITEMS, shared.COMBINATIONS, shared.EVENTS,
                                                        shared.PATROLS, shared.PUZZLE_WIDGETS)

# Ids the first floor used to declare (renamed or retired): build_first_floor.py removes them from adventure.json.
RETIRED = ['dead_goblin',
           # baked art replaced by engine features: the override's glow sheet (sprite.glow) and the line's sag frames
           # (object.line + traverse.along)
           'hub_override_lit_closed', 'gap_line_bounce', 'gap_line_bounce_back']
