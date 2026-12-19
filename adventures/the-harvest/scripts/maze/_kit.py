"""The helpers every maze module uses: the first floor's kit (tools/advkit's M, I, obj, SEQ, F, SF ... and the
adventure-rooted sprite_file, sidecar, VO) plus the maze's own (REVAMP.md is the design).

Read REVAMP.md's section for your zone first: it is the contract (view ids, flags received and handed on, items).
"""
import glob, json, os, sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))          # scripts/, so first_floor is importable
from first_floor._kit import *                       # noqa: F401,F403  (advkit helpers, sprite_file, sidecar, VO, PAINTED ...)
from first_floor._kit import _SCN                   # noqa: F401  (the adventure folder)


# ── the three zones: how a room in each is lit, what it sounds like ─────────────────────────────────────────────────
# sprite_filter lights the hero and the props like the painting (the sprite-light lint reads it); tune per view if the
# lint says so. Music is the owner's score (audio/music/); beds are the stand-ins in audio/maze/ (make_maze_audio.py).
ZONES = {
    "outer": {"sprite_filter": "brightness(0.7) sepia(0.25) saturate(1.1)", "music": "audio/music/corridors.mp3",
              "ambient_audio": "audio/maze/maze_duct_bed.mp3", "checkpoint": ("outer", "the vent junction")},
    "gut":   {"sprite_filter": "brightness(0.8) sepia(0.1) hue-rotate(-12deg) saturate(0.9)", "music": None,
              "ambient_audio": "audio/maze/maze_gut_bed.mp3", "checkpoint": ("gut", "the Warren ledge")},
    "core":  {"sprite_filter": "brightness(0.85) sepia(0.35) saturate(1.2)", "music": "audio/music/alarm.mp3",
              "ambient_audio": "audio/maze/maze_core_bed.mp3", "checkpoint": ("core", "the Core Duct")},
}

# The maze's sound ids for play_sound / cycle phases / patrols (merged into setting.sounds by build_maze.py).
SOUNDS = {
    "purge_warning": "audio/maze/maze_purge_warning.mp3",
    "purge_roar": "audio/maze/maze_purge_roar.mp3",
    "valve_squelch": "audio/maze/maze_valve_squelch.mp3",
    "vesk_chitter_1": "audio/maze/maze_vesk_chitter_1.mp3",
    "vesk_chitter_2": "audio/maze/maze_vesk_chitter_2.mp3",
    "vesk_chitter_3": "audio/maze/maze_vesk_chitter_3.mp3",
    "pod_clamps": "audio/maze/maze_pod_clamps.mp3",
    "pod_launch": "audio/maze/maze_pod_launch.mp3",
    "siphon_die": "audio/maze/maze_siphon_die.mp3",
}


def maze_view(id, name, background, zone, character, objects, hints, walk_area=None, **extra):
    """A maze room: the zone's light, music and bed filled in (any of them overridable in extra). character is
    {"x", "y", "facing"} (sprite_set idle is added). walk_area: MAZE_FLOOR(id) plus a depth_scale fitted to the painting,
    or None for a close-up or sub-view (give it back_label in extra)."""
    z = ZONES[zone]
    v = {"id": id, "name": name, "background_key": id, "background_file": background, "objects": list(objects),
         "character": {"sprite_set": "idle", **character}, "hints": list(hints),
         "sprite_filter": z["sprite_filter"], "ambient_audio": z["ambient_audio"], "enter_sound": "crawl"}
    if z["music"]:
        v["music"] = z["music"]
    if walk_area is not None:
        v["walk_area"] = walk_area
    v.update(extra)
    return v


def EXIT(id, label, x, y, w, h, to, at, move_then=(), look=None, when=None, blocked=None, arrow=None):
    """A way out that names where it goes. to/at: the view and the spot (x, y, facing) he arrives at. Every verb
    answers: Look says where it leads (look=...), Move goes (or, while `when` doesn't hold, says `blocked`), Hand and
    Talk point at the move. arrow: '←', '→', '↑', '↓' in the label, like the first floor's."""
    shown = f"{arrow} {label}" if arrow in ("←", "↑", "↓") else (f"{label} {arrow}" if arrow else label)
    go = [VIEW(to, at=at), *move_then]
    inter = [I("look", M(look or f"{label}."))]
    if when:
        inter.append(I("move", go, when=when))
        inter.append(I("move", M(blocked or "Not that way, not yet.")))
    else:
        inter.append(I("move", go))
    # Hand goes too (a player who grabs the edge of a duct means to climb through it)
    inter += [dict(x, verb="hand") for x in inter if x["verb"] == "move"]
    inter.append(I("talk", M("I listen at the opening. Air, and the ship's slow breathing.")))
    return {"id": id, "name": label, "description": look or label, "position": {"x": x, "y": y},
            "size": {"width": w, "height": h}, "visual": {"color": "rgba(100, 130, 200, 0.2)", "label": shown, "nav": True},
            "interactions": inter}


def MAZE_FLOOR(view_id):
    """walk_area {"floor", "blocked"} traced from backgrounds/floor_masks/<view>.png by a zone's floor script into
    scripts/maze/floors_<zone>.json (advkit.floors.floor_mask_from_painting + walk_area_from_mask; CLAUDE.md rule 16).
    Never type a floor by hand."""
    for path in sorted(glob.glob(os.path.join(_HERE, "floors_*.json"))):
        with open(path) as f:
            d = json.load(f)
        if view_id in d:
            return d[view_id]
    raise KeyError(f"{view_id}: no floor traced yet (scripts/maze/floors_<zone>.json)")


def ZONE_CHECKPOINT(zone):
    cp, text = ZONES[zone]["checkpoint"]
    return CHECKPOINT(cp, text=text, no_undo=True)
