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
