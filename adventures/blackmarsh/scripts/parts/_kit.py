"""The helpers every part uses: tools/advkit's (advkit.adventure), the thin Blackmarsh variants (one_hero_pose, CH, sp,
inv_item, add/the), the day loop (DAY, MORNING, ...), the payment conditions and where Gus stands.

Part of Blackmarsh's generator (scripts/build_adventure.py runs the parts in order). Edit here, never adventure.json."""
import copy
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # adventures/blackmarsh/scripts
sys.path.insert(0, os.path.join(HERE, "../../../tools"))
from advkit import adventure as kit
from advkit import voice as voicekit  # noqa: E402
from advkit.adventure import *  # noqa: F401,F403  (M, SF, I, DLG, CH, F, NF, ST, H, sprite, pose, Cues, ...)

def have(path):
    """An owner's picture that is wired in once its file exists (nothing shows before it lands)."""
    return os.path.exists(os.path.join(HERE, "..", path))


# ── thin local variants (named apart from advkit's own: one_hero_pose, inv_item, after_said, zoom_on, lie_in_bunk, answers_as) ──────────────────────────────────────────────────
def one_hero_pose(obj_id, seconds, after=()):
    """advkit's one_hero_pose(), one hero at a time (the panel's round 8: lying on the bunk, then talking into the bowl, showed
    him twice): each pose names its sprite as the hiding pose, so the engine puts away the pose shown before it."""
    return kit.pose(obj_id, seconds, after, one_hero=True)
def held_pose(obj_id, *lines, now=(), late=()):
    """A pose held for as long as his words describe it (panel polish round 1: the door gap's crouch, the sock hook and
    the mirror stood him up 3 s into a 9 s line, the thing already in his pocket): the pose and his first line with `now`
    (flags, score, what leaves his hands: so leaving can't undo them), each further line after the one before it, then,
    once the last is said (its voice, or its reading time), `late` (the thing arriving in his hands) and he gets up.
    in_view=False: the deed rides the last beat, so it follows him if he walks off mid-line."""
    beats = [kit.BEAT(lines[0], *now)] + [kit.BEAT(l, after_voice=True, wait=0.3) for l in lines[1:]]
    if obj_id.startswith(("gus_kneel", "gus_crouch")):   # off his knees through the half-rise; what comes to his hands after it
        rise = {"type": "play_pose", "steps": [{**RISE_POSE["steps"][0], "effects": [HIDE(obj_id)]}]}
        if late:
            rise["then"] = list(late)
        beats.append(kit.BEAT(dict(STOP_HIDING), rise, after_voice=True, wait=0.2))
    else:
        beats.append(kit.BEAT(HIDE(obj_id), dict(STOP_HIDING), *late, after_voice=True, wait=0.2))
    return kit.hero_pose(obj_id) + [kit.SEQ(*beats, in_view=False)]


# halfway up from a squat or a kneel, hands on the front knee (build_floor.py gus_rise.png), played where he stands as he
# gets up from every kneel and crouch (polish round 5: he popped from the floor to standing; Follow the Water's ease poses)
RISE_POSE = {"type": "play_pose", "steps": [{"sprite_set": "rise", "seconds": 0.45}]}

VOICES = json.load(open(os.path.join(HERE, "../audio/voice/voices.json")))   # exact line text -> clip (install_voice.py)
_KIT_CH = CH
def CH(label, then, when=None, say=None, words=None, **kw):
    """advkit's CH(); a choice whose words Gus has recorded (audio/voice/ch_*.mp3, voices.json by exact text) opens
    with him saying them aloud: the choice becomes a talk (advkit.voice.chain_all below: the deeds at once, each answer after the
    line before it, its voice attached by text)."""
    quoted = '"' + label.strip().strip('"\u201c\u201d') + '"'   # his spoken words, as recorded (in quotes)
    if say is None and words is None and VOICES.get(quoted, "").startswith("audio/voice/ch_"):
        then = [M(quoted, speaker="Gus"), *(then if isinstance(then, list) else [then])]
    return _KIT_CH(label, then, when, say=say, words=words, **kw)

def CH_SAID(label, then, when=None, **kw):
    """A choice whose `then` already says his recorded words itself (a hand-built sequence opening with them): no
    spoken line put in front of it (cell.py chow_trip)."""
    return _KIT_CH(label, then, when, **kw)

def sp(name, w, h, cols=1, fps=0, scale=2.0, **kw):
    """A one-row sprite sheet from sprites/<name>.png (Blackmarsh is 480x270 game pixels: sprites are drawn at 2.0, one
    sprite pixel per game pixel; the ones cut from the 1920-wide paintings at 0.5)."""
    return sprite(f"sprites/{name}.png", w, h, cols, 1, fps, scale, **kw)

def face_sp(face, cols, **kw):
    """A face at the door window: the day faces are read at two sheet pixels a game pixel (10 x 94 at scale 1.0, the
    panel's round 21: a face reads in the slit; metadata.lint.fine_sprites), Kroll's night sliver at the grid."""
    return sp(face, 5, 47, cols, 2, **kw) if face.endswith("_night") else sp(face, 10, 94, cols, 2, scale=1.0, **kw)
FINE_FACES = ("face_dunleavy", "face_kroll", "face_shoes")

_MOUTHS = json.load(open(os.path.join(HERE, "mouths.json"), encoding="utf-8"))   # build_mouths.py


def mouth(sheet, speaker):
    """speaker + talk_overlay for a person's sheet (Ground Rule 26: their mouth moves on their own voiced lines), from
    the overlays build_mouths.py draws; {} for a sheet it draws none for (Kroll's night sliver)."""
    return {"speaker": speaker, "talk_overlay": _MOUTHS[sheet]} if sheet in _MOUTHS else {}


_GUS_TALK = json.load(open(os.path.join(HERE, "gus_talk.json"), encoding="utf-8"))   # build_gus_talk.py


def gus_talk(key):
    """Gus's own mouth (owner, Dec 21 2026: the hero always talks on screen): the talk_overlay build_gus_talk.py draws
    for his `idle`/`walk` set or a pose sheet, as {"talk_overlay": ...}; {} for one it draws none for. No `speaker`:
    a sprite with mouth art and no speaker follows the hero's own lines."""
    return {"talk_overlay": _GUS_TALK[key]} if key in _GUS_TALK else {}


def inv_item(id, name, desc, icon, look, art=True, examine_first=()):
    """advkit's inv_item(): built-in icon, and (art=True) the drawn icon items/<id>.png; examine_first= come before the Look."""
    d = kit.item(id, name, desc, look, icon=icon)
    d["examine"][0:0] = list(examine_first)
    if art:
        d["icon_file"] = f"items/{id}.png"
    return d

objects = []
def the(oid):
    return next(o for o in objects if o["id"] == oid)
def add(o):
    objects.append(o)
    return o

NAV = "rgba(100,150,255,0.30)"
PERSON = "rgba(230,140,90,0.40)"
ITEMC = "rgba(240,220,120,0.50)"

# the day loop (advkit.adventure.DayLoop): the time and sched flags, the clock moves, the status chip's day plan.
# The went_out and cover flags are put back each morning; the rest of the wake is WAKE's own (below).
DAY = DayLoop(slots=("morning", "evening", "night"), schedule=("yard", "showers"),
              daily={"went_out": "false", "cover": "false"}, wake_order=("time", "daily", "rotate"),
              day_labels={"yard": "Yard day", "showers": "Shower day"},
              counter="day")   # the day number on the chip (owner, Dec 5 2026); only shown, never read: the proof never sees it
MORNING, EVENING, NIGHT = (DAY.when(s)[0] for s in DAY.slots)
YARD_DAY, SHOWER_DAY = (DAY.when(day=d)[0] for d in DAY.schedule)
NOT_OUT = NF("went_out")
def NOT(c):
    """The opposite of one condition (flag, item, any/all), for visible_when pairs that must never both hold."""
    t = c["type"]
    if t in ("flag_is", "flag_not"):
        return {**c, "type": "flag_not" if t == "flag_is" else "flag_is"}
    if t in ("has_item", "not_has_item"):
        return {**c, "type": "not_has_item" if t == "has_item" else "has_item"}
    return {"type": "all_of" if t == "any_of" else "any_of", "conditions": [NOT(x) for x in c["conditions"]]}
# Dunleavy is at the door window to be paid (owner, Dec 5 2026: "it needs to be very explicit that he's at the door,
# instead of Shoes"): a yard-day morning before he goes out, not yet paid, with something to pay him with. His face
# fills the glass instead of Shoes's (dunleavy_waiting, shoes_face: visible_when), and the door, the window, the slot
# and the tray all take the payment.
PAY_WITH = ANY(HAS("ruiz_marker"), ALL(HAS("stamp_book"), F("knows_debt")))
PAY_DUE = [MORNING, YARD_DAY, NOT_OUT, NF("bribed"), PAY_WITH, NF("shoes_paying")]   # not while Shoes is still at the glass paying for his radio
# while Dunleavy can be paid, the door's things stand him at the slot (PAY_SPOT: the floor's point nearest the gus_slot
# pose's own spot, (765, 622), which is a few units off the floor's edge), so paying is one walk, not a walk to AT_DOOR
# and then a step (panel polish round 1: the tray's walk-then-shuffle again); bribe() walks there too
PAY_SPOT = (757, 634, "right")
PAY_STAND = [{"when": PAY_DUE, "walk_to": {"x": PAY_SPOT[0], "y": PAY_SPOT[1], "facing": "right"}}]
NOT_PAY_DUE = NOT(ALL(*PAY_DUE))
DUNLEAVY_ASKS = "\"Mulvaney. You got something for me?\""   # his arrival line (silent: no take recorded yet)
DUNLEAVY_ARRIVES = [M("No Shoes at the glass this morning. Dunleavy's face fills it, and he's looking right at me."),
                    M(DUNLEAVY_ASKS, speaker="Dunleavy")]
WATCHING = {"type": "cycle_is", "cycle": "camera_sweep", "phase": "watching"}
KROLL_NEAR = {"type": "patrol_near", "patrol": "kroll_round"}
LINES = ("fishing_line", "hook_line")
SAWING = ANY(ST("vent_grille", "bolted"), ST("vent_grille", "half"))

def after_said(prev, *effects, gap=0.4):
    """A sequence beat after the line whose text is `prev`: after its voice once it has one (a rebuild picks the clip up
    from voices.json), until then after its reading time (the engine's own estimate), so a beat never waits on a
    silent line by after_voice (the validator counts only voiced lines as something to wait for)."""
    if prev in VOICES:
        return kit.BEAT(*effects, after_voice=True, wait=gap)
    return kit.BEAT(*effects, wait=round(voicekit.reading_seconds(prev) + gap, 2))

def zoom_on(focus, zoom, seconds=1.2):
    """camera_zoom: push the room's camera in on a point (zoom 1 eases back out)."""
    return {"type": "camera_zoom", "focus": list(focus), "zoom": zoom, "seconds": seconds}

# Where Gus stands for things.
AT_DOOR = (750, 645, "right")
START = (575, 672)          # Gus's start spot in the cell: between the grille and the bowl, clear of both (polish round 2:
                            # at (620, 660) he stood in front of the toilet, and a Look at it covered what he described)
OFF_HOLE = (396, 700, "down")   # a step aside from the open hole (polish round 4): its black clear of his figure, facing us
AT_GRILLE = (484, 660, "up")   # a step back from the wall: where he kneels to saw it and crawls in (Gus's second drawing)
GRILLE_FEEL = (373, 640, "right")   # kneeling at the grille's left end, his fingers on the mortar (art.py gus_kneel_grille; polish round 3)
GAP_CROUCH = (765, 640)              # crouched at the door's gap (art.py gus_crouch): the request form slid under (polish round 3)
UNDER_ROOF = (465, 600, "up")
AT_PINES = (372, 652, "up")  # the yard: his start spot and where he flashes the mirror, off the drain grate
# Where he arrives when a walk-out brings him into a room: just inside the way he came in, clear of the people
# (the panel's round 10: without an `at` he kept the cell door's x and landed on the CO in the chow hall). Check with
# `node tools/preview-hotspots.mjs adventures/blackmarsh/adventure.json <view> --stands`.
IN_YARD = (240, 680, "right")       # inside the gate, right of Dunleavy outside it (his sprite spans x 46-171)
IN_SHOWERS = (680, 700, "left")     # inside the bars, left of the two guards outside them (x 788 on)
IN_CHOW = (655, 560, "left")        # in from the detector door at the back right, left of the CO (his sprite spans x 705-823)
IN_CELL = (750, 645, "left")        # back through the cell door on the right, facing into the cell (AT_DOOR faces the door)
def ARRIVE(view_id, spot, **kw):
    """set_view with an arrival spot (x, y, facing)."""
    return VIEW(view_id, at={"x": spot[0], "y": spot[1], "facing": spot[2]}, **kw)
