"""Wren and the Frozen Flame: numbers the art scripts share (no code runs here).

The state edits: each is the room's raw picture with one area painted magenta, repainted by Gemini, and only that area
is kept (build_states.py reads it on the room's own grid and cuts it out as a sprite over the room)."""

# polygons in the raw rooms' pixels (1376x768)
EDITS = {
    # the big barn doors, standing open on the sunny yard (den.barn_open)
    'barn_open': {'room': 'den', 'poly': [(1166, 188), (1376, 118), (1376, 712), (1166, 606)]},
    # the herb cabinet with its doors open (workshop.cabinet_open)
    'cabinet_open': {'room': 'workshop', 'poly': [(440, 252), (690, 252), (690, 602), (440, 602)]},
}

# the rooms' raw pictures. The Dec 16 2026 redraw (backgrounds/raw/<room>.png) put every room on the 480 grid; the
# Dec 17 2026 pass (backgrounds/raw/v2/) is an edit of each of those pictures, with the partner's painted room
# (backgrounds/source/v1/) attached for its richness: the same layout, more little things, warmer light
# (prompts/<room>_rich.txt). The state edits are made on these, so they match the room they sit on.
ROOM_RAW = {
    'den': 'backgrounds/raw/v2/den.png',
    'workshop': 'backgrounds/raw/v2/workshop.png',
    'warmhouse': 'backgrounds/raw/v2/warmhouse.png',
    'ending': 'backgrounds/raw/ending.png',
    'yard_dusk': 'backgrounds/raw/yard_dusk.png',   # the opening's first scene (build_intro.py)
}
STATE_RAW = {'barn_open': 'backgrounds/raw/v2/barn_open.png', 'cabinet_open': 'backgrounds/raw/v2/cabinet_open.png'}

# fixes to a room's v2 picture: one area repainted on a magenta mask and merged back in game pixels by build_rooms.py
# (the rest of the room is kept pixel for pixel). The workshop's rich edit lit embers under Oda's cauldron, which
# the words say is cold ("Cold, because the fire's out"): the hearth's inside is repainted cold.
FIXES = {
    'workshop_cold_hearth': {'room': 'workshop', 'poly': [(742, 440), (884, 440), (884, 600), (742, 600)],
                             'raw': 'backgrounds/raw/v2/workshop_cold_hearth.png'},
}
# the warm house's rich edit left a dark teal strip of wall right of the glass door: repainted as the end wall's
# honey-brown planks
FIXES['warmhouse_end_wall'] = {'room': 'warmhouse', 'poly': [(1318, 0), (1376, 0), (1376, 690), (1318, 690)],
                               'raw': 'backgrounds/raw/v2/warmhouse_end_wall_b.png'}
