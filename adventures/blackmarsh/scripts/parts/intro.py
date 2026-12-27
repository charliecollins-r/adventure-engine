"""The opening cinematic (setting.intro_scenes, about 30 s): how Gus got here, before the wake-up in the cell.

Part of Blackmarsh's generator (parts/sound.py adds it to the setting). Edit here, never adventure.json.

  1. The marsh at four in the morning, in the rain: the ending's own painting (backgrounds/ending_marsh.webp, the
     outfall he walks out of at dawn) darkened to night by a `shade`, the tower's searchlight sweeping the water
     (sprites/intro_searchlight.png, turned about the lamp with `spin`) and the prison bus coming along the causeway
     (sprites/intro_bus.png) to the wall, where a gate clangs shut far off. So the ending rhymes with the opening:
     he arrives on that causeway at night and leaves past the same tower at dawn. The camera pushes in from the
     whole marsh to about 1.6x on the causeway's end (`camera`), so the bus grows into the frame as the light finds it.
  2. The cell door's window from inside, at night: the door slams (a shake), a guard walks away down the tier, and
     the line on why he's here.
  3. The cell as the game starts, Gus lying on the bunk where the opening finds him, then a cut into play.

The platform narrator (owner, Dec 19 2026: 20-30 s, a few lines of back story so nobody goes in cold) reads five dry
lines over it: the place over the marsh, who is on the bus, why he's there over the shut door and Danny's letters
over the cell (round 21, Dec 20 2026: cut from about 35 s to 30 by the gaps between the takes, not the takes; the
first-room confirmation panel, Dec 27 2026: it still measured 32.5-34 s on a loaded machine, so David's clips are
tightened by scripts/tighten_intro_narr.py, the pauses inside each line held to 0.15 s and read 5% faster, about
2.5 s in all, with the gaps between takes, the slam's beat and the last tail a little shorter: about 28 s). Each is a caption wired to its clip
(audio/voice/intro_narr_0N.mp3, or a take by exact text in voices.json) until the narrator records them. The marsh
cuts to the door on the slam (a hard cut is the point there); the door window dissolves into the cell's own door window,
and the camera pulls back to the whole cell.

The sprites are drawn by scripts/build_intro.py on the game's grid (scale 2.0: one sprite pixel per game pixel); the
sounds by scripts/make_audio.py `intro` (recorded since Dec 27 2026: the rain and the bus are ElevenLabs takes, the far
gate the fence's and the slam's takes, the guard walking away cut from Kroll's round) plus the game's own door_slam. No Gemini picture, no voice.
"""
from ._kit import have, VOICES

SX, SY = 1920 / 960, 1080 / 720      # the intro's canvas pixels per authoring unit


def _ease(k):
    k = min(1.0, max(0.0, k))
    return k * k * (3 - 2 * k)


def _sheet(name, w, h, cols, **kw):
    return {"file": f"sprites/{name}.png", "frame_width": w, "frame_height": h, "columns": cols, "scale": 2.0, **kw}


# Scene 1's layout, in 960x720 units read off the marsh painting (1920x1080, redrawn Dec 19 2026): the far causeway's
# top edge at y 535 (the bus's wheels on it), the wall's left end at x 1405, the tower's lamp at (1755, 364).
ROAD_Y = 535 * 720 / 1080
WALL_X = 1405 / 2
LAMP = (1755 / 2, 364 * 720 / 1080)
BUS_FIRST = 460                      # where the bus first shows: the causeway's start, right of the cattails
BUS_SECS, BUS_LEAD = 9.0, 1.2        # the bus's eased run, started BUS_LEAD s in so it enters already rolling
BUS_TO = WALL_X - 15                 # its centre when it stops: the headlight's beam on the wall's corner
_k0 = _ease(BUS_LEAD / BUS_SECS)
BUS_FROM = round((BUS_FIRST - _k0 * BUS_TO) / (1 - _k0), 1)   # so it shows first at BUS_FIRST, clear of the reeds
BUS_STOP = BUS_SECS - BUS_LEAD       # seconds into the scene when it stops
SWEEP = 25.0                         # degrees the searchlight turns before the bus stops (up to along the causeway)
LIGHT_H = 27 * 2 * 2 / SY            # the searchlight sheet's height in units (27 px at scale 2: 4 canvas px a pixel)
PUSH = 1.6                           # the camera's zoom on the causeway's end at the scene's close
# the push's centre: on the bus where it stops, as far right as the zoom allows (480 * (1 - 1/PUSH) = 180 units), so
# the tower's lamp stays in the frame with it
PUSH_X = round(min(BUS_TO - 480, 480 * (1 - 1 / PUSH)), 1)
PUSH_Y = round(ROAD_Y - 360 - 20, 1)  # a little above the road: the wall and the tower over the bus
DOOR_HOLD = 1.2                      # the shut door's beat, between the bus's last line and the cell (keeps the opening near 30 s)
GAP = 0.05                           # silence between two takes (the player adds 0.3 s after each clip)
# the cell door's window (door_window's hotspot centre, 960x720) and the push that fills the frame with it as the door
# shot's window does; at 3.8 the window sits mid-frame without the camera passing the painting's right edge
CELL_WINDOW = (833, 221)
CELL_PUSH = 3.8
SLAM_BEAT = 0.25                     # the slam heard alone before the door's line


def NARR(clip, text, **kw):
    """An intro line the platform narrator reads: its take by exact text, else audio/voice/<clip>.mp3 once installed."""
    v = VOICES.get(text) or (f"audio/voice/{clip}.mp3" if have(f"audio/voice/{clip}.mp3") else None)
    return {"text": text, **({"voice": v} if v else {}), **kw}


INTRO_LINES = [   # (clip, text): the narrator batch and the intro read the same words
    ("intro_narr_01", "Blackmarsh Supermax. Four in the morning."),
    ("intro_narr_02", "An asylum in 1911, a prison since, with miles of marsh on every side."),
    ("intro_narr_03", "On the bus, Gus Mulvaney: forty, an elevator mechanic, twelve years for a robbery."),
    ("intro_narr_04", "His kid brother Danny pulled it. Gus was the one with no record to lose."),
    ("intro_narr_05", "Danny writes every month to say sorry. Gus never writes back."),
]
NL = [NARR(c, t) for c, t in INTRO_LINES]


def scenes(landing_sprites=(), landing_lights=()):
    """The three scenes. landing_sprites/landing_lights: the cell's own sprites and lights as the game starts (parts/
    sound.py reads them off the built objects with as_intro_sprite()), so the cut into play changes nothing."""
    if not have("backgrounds/ending_marsh.webp"):
        return []
    marsh = {
        "background": "backgrounds/ending_marsh.webp",
        "fade_in": 0.4,
        "loop": "audio/intro_rain.mp3",
        "sound": "audio/intro_bus.mp3",
        "sounds": [{"file": "audio/intro_gate.mp3", "delay": round(BUS_STOP + 0.3, 2)}],
        "effects": [
            # night over the dawn painting: deep blue over everything, the sky a little darker still
            {"type": "shade", "color": [6, 12, 32], "from": 0.72, "to": 0.72, "seconds": 0.1},
            {"type": "shade", "color": [4, 8, 22], "from": 0.45, "to": 0.45, "seconds": 0.1, "direction": "down",
             "area": [0, 0, 960, 330]},
            {"type": "particles", "motion": "fall", "area": [0, 0, 960, 720], "count": 150, "color": [170, 186, 214],
             "size": 2, "speed": 460, "alpha": 0.5},
        ],
        "ambient_lighting": {"lights": [
            {"x": LAMP[0] / 960, "y": LAMP[1] / 720, "radius": 0.035, "color": [255, 238, 170], "alpha": 0.55,
             "pulse_speed": 0.6, "pulse_amount": 0.15},
        ]},
        "sprites": [
            # the searchlight: from down across the water (150°) up to along the causeway, catching the bus as it stops
            {**_sheet("intro_searchlight", 240, 27, 1), "frame_rate": 0, "opacity": 0.85,
             "at": [LAMP[0], round(LAMP[1] + LIGHT_H / 2, 1)], "rotate": 136, "spin": round(SWEEP / BUS_STOP, 2), "fade": 0.6},
            {**_sheet("intro_bus", 38, 10, 2), "frame_rate": 6, "at": [BUS_FROM, round(ROAD_Y, 1)],
             "move": {"to": [BUS_TO, round(ROAD_Y, 1)], "seconds": BUS_SECS, "delay": -BUS_LEAD}, "fade": 0.5},
        ],
        "camera": {"from": {"zoom": 1.0, "x": 0, "y": 0}, "to": {"zoom": PUSH, "x": PUSH_X, "y": PUSH_Y},
                   "seconds": round(BUS_STOP + 2.5, 1)},
        # the place as the bus comes on and reaches the wall, then who is on it (the independent panel's round 25: "On
        # the bus" was said over the door window, a shot later), over the held push on the bus at the gate
        "lines": [{**NL[0], "pause": GAP}, {**NL[1], "pause": GAP}, {**NL[2], "pause": GAP}],
        "hold": round(BUS_STOP + 1.4, 1), "tail": 0.1, "transition": "cut",   # a hard cut on the slam
    }
    door = {
        "background": "backgrounds/door_window_night.webp",
        "loop": "audio/intro_rain.mp3",
        # the game's own door slam, a little under its in-game level (the loudness table's effect range)
        "sounds": [{"file": "audio/door_slam.mp3", "volume": 0.55}, {"file": "audio/intro_walkaway.mp3", "delay": 0.7}],
        # the slam, then dust shaken loose drifting down through the tier lamp's light in the wired glass
        "effects": [{"type": "shake", "amount": 7, "until": 0.45},
                    {"type": "particles", "motion": "fall", "area": [420, 60, 140, 380], "count": 14,
                     "color": [255, 222, 160], "size": 2, "alpha": 0.6, "speed": 16, "delay": 0.3, "fade_in": 0.8}],
        # the tier's lamp outside the window
        "ambient_lighting": {"lights": [
            {"x": 0.507, "y": 0.155, "radius": 0.07, "color": [255, 214, 140], "alpha": 0.35, "pulse_speed": 0.9,
             "pulse_amount": 0.3},
        ]},
        # the slam and the guard's steps going off down the tier, then why he's here over the shut door (polish round 6:
        # the opening ran 33.1 s against the 30 s bar; the line moved here from the cell, after a beat for the slam,
        # instead of waiting out the door's hold in silence: no word cut, no take changed)
        "lines": [{**NL[3], "pause": SLAM_BEAT}],
        "hold": DOOR_HOLD,
        "fade_in": 0.05, "tail": 0.1,
        # the door's wired window dissolves into the same window seen from inside the cell (the cell scene's camera)
        "transition": "dissolve", "transition_seconds": 1.0,
    }
    cell = {
        "background": "backgrounds/cell_day.webp",
        "sprites": list(landing_sprites),
        **({"ambient_lighting": {"lights": list(landing_lights)}} if landing_lights else {}),
        # Danny's letters, over the bunk the game opens on
        "lines": [{**NL[4], "pause": 0}],
        # starts pushed in on the cell door's own wired window, so the door shot's strip dissolves onto the same strip,
        # then pulls back to the whole cell (first-impression panel, Dec 27 2026: from the whole room the dissolve
        # ghosted the strip over the shelf and grille as a pale bar)
        "camera": {"from": {"zoom": CELL_PUSH, "x": CELL_WINDOW[0] - 480, "y": CELL_WINDOW[1] - 360},
                   "to": {"zoom": 1.0, "x": 0, "y": 0}, "seconds": 3.0},
        "fade_in": 0.1, "tail": 0.1, "transition": "cut",
    }
    return [marsh, door, cell]


def _holds(cond, flags, states):
    """A start-of-game condition, for the few kinds a sprite's visible_when uses here (None: can't tell)."""
    t = cond.get("type")
    if t == "flag_is":
        return flags.get(cond["flag"]) == cond.get("value", "true")
    if t == "flag_not":
        return flags.get(cond["flag"]) != cond.get("value", "true")
    if t == "object_state":
        return states.get(cond["object"]) == cond["state"]
    if t in ("all_of", "any_of"):
        got = [_holds(c, flags, states) for c in cond["conditions"]]
        if t == "all_of":
            return False if False in got else (None if None in got else True)
        return True if True in got else (None if None in got else False)
    if t == "not_has_item":
        return True
    if t == "has_item":
        return False
    return None


def start_sprites(adventure, view_id, extra=()):
    """The intro sprites that draw view_id as the game starts: every sprite object in it shown at the start
    (initially_visible, its visible_with leader shown, its visible_when true on the starting flags and states), at its
    place, frame and rate, floor layer first; then `extra` (object ids shown by the opening's first beat, the lying
    pose). Raises on a visible_when it can't read, so a new kind of condition is never guessed."""
    objs = {o["id"]: o for o in adventure["objects"]}
    flags = dict(adventure.get("flags", {}))
    states = {o["id"]: o.get("initial_state") for o in adventure["objects"]}
    view = next(v for v in adventure["views"] if v["id"] == view_id)
    def shown(oid, seen=()):
        o = objs[oid]
        if o.get("initially_visible") is False or oid in seen:
            return False
        if o.get("visible_with") and not shown(o["visible_with"], (*seen, oid)):
            return False
        for c in o.get("visible_when", []):
            ok = _holds(c, flags, states)
            assert ok is not None, f"intro landing: can't read {oid}'s visible_when at the start: {c}"
            if not ok:
                return False
        return True
    def as_intro(o, frames=None):
        sp = o["sprite"]
        frame = 0
        for fw in sp.get("frame_when", []):
            if all(_holds(c, flags, states) for c in fw["when"]):
                frame = fw["frame"]
        out = {k: sp[k] for k in ("file", "frame_width", "frame_height", "columns", "scale")}
        out.update({"frame_rate": sp.get("frame_rate", 0) if frames is None and not sp.get("frame_when") else 0,
                    "at": [o["position"]["x"], o["position"]["y"]], "fade": 0})
        if sp.get("sequence"):
            out["frames"] = sp["sequence"]
        if out["frame_rate"] == 0:
            out["frames"] = [frames if frames is not None else frame]
        if sp.get("opacity") is not None:
            out["opacity"] = sp["opacity"]
        return out
    ids = [i for i in view["objects"] if objs[i].get("sprite") and shown(i)]
    ids.sort(key=lambda i: objs[i].get("layer") != "floor")
    return [as_intro(objs[i]) for i in ids] + [as_intro(objs[i], 0) for i in extra]
