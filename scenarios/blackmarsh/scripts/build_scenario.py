#!/usr/bin/env python3
"""Writes Blackmarsh's scenario.json. This script is the source of truth: edit it, never the JSON by hand.

Run from the repo root:  python3 scenarios/blackmarsh/scripts/build_scenario.py scenarios/blackmarsh/scenario.json
then:                    node tools/validate-scenario.mjs scenarios/blackmarsh/scenario.json

Structure (each object is defined once, in its room, with its poses, sprite, walk spot and warnings):
  1. shared moments    the day loop (wake, lights out, the hour out), Gus's poses, lines several objects share
  2. the rooms         in play order: the cell, the yard, the showers, the pipe chase, the chow hall; each room's
                       objects, then its view (hints included)
  3. items             inventory, combinations (near misses last), flags
  4. art wiring        pose sprites, faces at the door window, ambient props, people who answer like what they
                       stand at (the build_*.py scripts print the frame sizes used here), room light filters
  5. the scenario      setting, character, the camera's cycle, Kroll's night round, the status line
  6. sound             room beds and music, the sounds table; effects are sfx= tags on the lines that make them,
                       plus a short Cues table for objects whose appearance makes a sound

Helpers come from tools/advkit (advkit.scenario); the local obj(), inv_item() and sp() are thin Blackmarsh variants.
"""
import copy
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../tools"))
from advkit import scenario as kit
from advkit import voice as voicekit  # noqa: E402
from advkit.scenario import *  # noqa: F401,F403  (M, SF, I, DLG, CH, F, NF, ST, H, sprite, pose, Cues, ...)

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scenario.json')   # works from any folder
HERE = os.path.dirname(os.path.abspath(__file__))
def have(path):
    """An owner's picture that is wired in once its file exists (nothing shows before it lands)."""
    return os.path.exists(os.path.join(HERE, "..", path))


# ── thin local variants (named apart from advkit's own: one_hero_pose, inv_item, after_said, zoom_on, lie_in_bunk, answers_as) ──────────────────────────────────────────────────
def one_hero_pose(obj_id, seconds, after=()):
    """advkit's one_hero_pose(), one hero at a time (the panel's round 8: lying on the bunk, then talking into the bowl, showed
    him twice): each pose names its sprite as the hiding pose, so the engine puts away the pose shown before it."""
    return kit.pose(obj_id, seconds, after, one_hero=True)
VOICES = json.load(open(os.path.join(HERE, "../audio/voice/voices.json")))   # exact line text -> clip (install_voice.py)
_KIT_CH = CH
def CH(label, then, when=None, say=None, words=None):
    """advkit's CH(); a choice whose words Gus has recorded (audio/voice/ch_*.mp3, voices.json by exact text) opens
    with him saying them aloud: the choice becomes a talk (advkit.voice.chain_all below: the deeds at once, each answer after the
    line before it, its voice attached by text)."""
    quoted = '"' + label.strip().strip('"\u201c\u201d') + '"'   # his spoken words, as recorded (in quotes)
    if say is None and words is None and VOICES.get(quoted, "").startswith("audio/voice/ch_"):
        then = [M(quoted, speaker="Gus"), *(then if isinstance(then, list) else [then])]
    return _KIT_CH(label, then, when, say=say, words=words)

def sp(name, w, h, cols=1, fps=0, scale=2.0, **kw):
    """A one-row sprite sheet from sprites/<name>.png (Blackmarsh is 480x270 game pixels: sprites are drawn at 2.0, one
    sprite pixel per game pixel; the ones cut from the 1920-wide paintings at 0.5)."""
    return sprite(f"sprites/{name}.png", w, h, cols, 1, fps, scale, **kw)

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

# the day loop (advkit.scenario.DayLoop): the time and sched flags, the clock moves, the status chip's day plan.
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
        return BEAT_(*effects, after_voice=True, wait=gap)
    return BEAT_(*effects, wait=round(voicekit.reading_seconds(prev) + gap, 2))

def zoom_on(focus, zoom, seconds=1.2):
    """camera_zoom: push the room's camera in on a point (zoom 1 eases back out)."""
    return {"type": "camera_zoom", "focus": list(focus), "zoom": zoom, "seconds": seconds}

# Where Gus stands for things.
AT_DOOR = (750, 645, "right")
START = (620, 660)          # Gus's start spot in the cell: clear of the grille, so the grille reads first
AT_GRILLE = (482, 600, "up")
UNDER_ROOF = (465, 600, "up")
AT_PINES = (372, 652, "up")  # the yard: his start spot and where he flashes the mirror, off the drain grate
# Where he arrives when a walk-out brings him into a room: just inside the way he came in, clear of the people
# (the panel's round 10: without an `at` he kept the cell door's x and landed on the CO in the chow hall). Check with
# `node tools/preview-hotspots.mjs scenarios/blackmarsh/scenario.json <view> --stands`.
IN_YARD = (240, 680, "right")       # inside the gate, right of Dunleavy outside it (his sprite spans x 46-171)
IN_SHOWERS = (680, 700, "left")     # inside the bars, left of the two guards outside them (x 788 on)
IN_CHOW = (620, 680, "left")        # in from the detector door, left of the CO (his sprite spans x 705-823)
def ARRIVE(view_id, spot, **kw):
    """set_view with an arrival spot (x, y, facing)."""
    return VIEW(view_id, at={"x": spot[0], "y": spot[1], "facing": spot[2]}, **kw)


# ═════════════════════════════════════════════════════════════════════════
# 1. SHARED MOMENTS
# ═════════════════════════════════════════════════════════════════════════
# ── the day loop: morning (yard or showers), evening (chow, once step-down is approved), night ──
SHAKEDOWN_DEATH = DIE("Shakedown", "Sergeant Kroll tossed your cell at six a.m. and found a shower-block mirror down your jumpsuit. Thirty more days, and the mirror went in a bin. When the tier whispers \"shakedown\", stash it somewhere a man with a flashlight won't look.")
def _morning_lines(shakedown):
    """The morning's lines, one flat talk. `shakedown`: the morning after the mirror goes missing from the showers,
    Kroll tosses the cell (warned at lights out); its score and flag go first, with the step-down approval (a deed
    in a later line once waited for the lines before it, and a player out of the door by then went to the chow
    hall's door unapproved)."""
    return [
        SF("slip_day", "old"), IF([F("chow_privilege", "pending")], [SF("chow_privilege", "true"), SF("slip_day", "new")]),
        *([SF("shakedown_done"), SCORE("shakedown", 1)] if shakedown else []),
        # at most three boxes a morning (the panel's round 8): the count only on a morning with no other news, and on
        # the shakedown morning Kroll's tossing is the news (the status line says what day it is)
        *([] if shakedown else [IF([F("slip_day", "old")], [M("Six a.m. The count. A flashlight in the window, a grunt, gone. Then the slot clanks open and breakfast slides in.")])]),
        *([] if shakedown else [IF([F("sched", "showers")],
           [SEQ(kit.BEAT(M("\"Showers today, D-Block. That's not a question.\"", speaker="Kroll")), kit.BEAT(M("He'll come for me when I knock."), after_voice=True, wait=0.5))],
           [IF(PAY_DUE[2:], DUNLEAVY_ARRIVES, [M("Down the tier, Dunleavy's keys: yard day. If I want my hour outside, I knock on the door.")])])]),
        IF([F("slip_day", "new")], [M("A slip comes in with breakfast, stamped and initialed: STEP-DOWN PROGRAM, D-14, EVENING CHOW, THREE MEALS, GOOD BEHAVIOR REQUIRED. Approved in one night. Nobody reads the rule book.")]),
        *([M("Before the oatmeal's cold, the door bangs open: shakedown. Kroll strips the bunk, shakes the Bible by its spine, shines his light into the bowl."),
           M("\"Somebody walked off with a mirror, Mulvaney. I know it was you. I just can't prove it yet.\""), M("He never looks behind the bowl. Never has.")]
          if shakedown else []),
    ]
_MORNING_LINES = [IF([F("mirror_taken"), NF("shakedown_done")], _morning_lines(True), _morning_lines(False))]
# Lying in the bunk: the lying pose in his place, hidden from the count, standing beside the bunk so a click to walk
# gets him up from there (start_hiding's object and at: the pose goes away by itself when he gets up)
INTRO_LIGHTS = "They say after a week you stop hearing the lights hum. I've been in here three hours."
INTRO_DANNY = "Twelve years for a robbery my kid brother Danny pulled. He was nineteen. I was the one with no record to lose."
INTRO_DAY = "Day one of sixty in the Hole. Cell D-14: seven feet by ten, a bunk, a steel toilet, a shelf and a door. Breakfast just came through the slot."
INTRO_COUGH = "Somebody on the other side of my left wall is coughing, slow and patient."
FACE_US = {"type": "set_character", "facing": "down"}   # turn to the camera where he stands
# ── The bunk: getting in and out of it, one declared sequence (the owner: "not enough frames") ──
# He sits on the bunk's edge with his feet here, and stands up here: the bunk's walk_to, every bunk pose's `at` (so a
# click to walk gets him up from where he sat), facing us, his back to the bunk.
BED_SPOT = {"x": 350, "y": 660, "facing": "down"}
# The in-between poses are the owner's Gemini edits, cut out by build_bed_poses.py, which lists them in
# sprites/bed_poses.json (a pose not listed is skipped). The set is closed (Dec 7 2026, the owner: "no more images
# from me"): the sit-up with his legs still on the bunk was dropped, elbow → legs over the edge is one step.
BED_POSES = json.load(open(os.path.join(HERE, "..", "sprites", "bed_poses.json"))) if have("sprites/bed_poses.json") else {}
# (pose, seconds it is held, sound as it starts). Getting up, in order; lying down plays the same poses backwards
# with its own timings. A sound whose pose is skipped moves on to the next pose that shows (or the end). Silent by the
# owner's call (Dec 5 2026: the stand-in creaks "didn't sound right"); only the room's bed plays under it.
BED_UP = [("gus_bunk_elbow", 0.5, None),           # up on one elbow
          ("gus_bunk_swing", 0.45, None),          # legs swing off the edge
          ("gus_sit_edge", 1.4, None),             # sits on the edge a moment: tired, in a cell, nowhere to be
          ("gus_bunk_push", 0.4, None),            # leans forward and pushes up off the mattress
          ("gus_bunk_lift", 0.25, None),           # weight onto his feet, hips lifting
          ("gus_bunk_rise", 0.3, None)]            # nearly up
BED_DOWN = [("gus_bunk_rise", 0.3, None), ("gus_bunk_lift", 0.25, None), ("gus_bunk_push", 0.35, None),
            ("gus_sit_edge", 1.2, None),            # the weight going down onto a two-inch mattress on steel
            ("gus_bunk_swing", 0.4, None), ("gus_bunk_elbow", 0.45, None)]
STAND_HOLD = 0.6        # standing where he sat, facing us, before he walks off (no pop from sitting into a stride)
def _bed_steps(steps):
    """The declared steps whose pose exists (gus_sit_edge always does; the others are listed in bed_poses.json)."""
    return [(pose_id, secs, sound) for pose_id, secs, sound in steps if pose_id == "gus_sit_edge" or pose_id in BED_POSES]
def bunk_moves(steps, pose_id=None, then=()):
    """Through the bunk poses `steps` in his place, then `pose_id` (None: none, he stands), then `then`, only while he
    is still in them (a click to walk gets him up and drops the rest): advkit's lie_down, a start_hiding with
    `steps` and `then` (SCENARIO_SCHEMA → Getting into and out of a hiding pose), standing at BED_SPOT."""
    return kit.lie_down(pose_id, _bed_steps(steps), then=then, at=BED_SPOT)
# A click to walk while he lies there (or sits, mid-way up or down) gets him up first: each bunk pose declares the rest
# of BED_UP from where it is as its exit_steps (SCENARIO_SCHEMA → Getting out of a hiding pose), the engine shows them
# and then he walks to the click. Quicker than the scripted get-up (he was asked to go somewhere): at most
# EXIT_STEP_MAX seconds a pose. New poses in sprites/bed_poses.json drop in by themselves.
EXIT_STEP_MAX = 0.4
def _exit_steps(after=None):
    order = [pose_id for pose_id, _, _ in BED_UP]
    rest = BED_UP[order.index(after) + 1:] if after in order else BED_UP
    return [{"object": pose_id, "seconds": min(secs, EXIT_STEP_MAX), **({"sound": sound} if sound else {})}
            for pose_id, secs, sound in _bed_steps(rest)]
BED_EXIT = {"gus_lie_back": _exit_steps(), **{pose_id: _exit_steps(pose_id) for pose_id, _, _ in _bed_steps(BED_UP)}}
BED_EXIT = {k: v for k, v in BED_EXIT.items() if v}
LIE = {"type": "start_hiding", "object": "gus_lie_back", "at": BED_SPOT}
def lie_in_bunk(then=()):
    """Down onto the bunk through BED_DOWN, lying there (LIE's pose), then `then` once he is lying."""
    return [bunk_moves(BED_DOWN, "gus_lie_back", then)]
IN_BED = lie_in_bunk()
def get_up(then=()):
    """From lying to standing at BED_SPOT, facing us; `then` after STAND_HOLD (walking off). Only while he is still
    lying there: a click to walk gets him up sooner, and then this does nothing."""
    return [IF([{"type": "is_hiding"}], [bunk_moves(BED_UP, then=[dict(STOP_HIDING), *([DELAY(STAND_HOLD, list(then))] if then else [])])])]
WAKE = DAY.sleep(   # morning, the daily flags put back, the other day's schedule; then the cell's own morning
    IF([ST("vent_grille", "open")], [SS("vent_grille", "cut"), HIDE("grille_hole")]),
    SS("tray", "full"), SHOW("tray"), SHOW("shoes_face"), SF("ate_chow", "false"),
    SF("heard_sleep_tight"),   # Kroll's "Sleep tight" at the door is the first lights out's only (LIGHTS_OUT)
    VIEW("cell"),
    # caught with the mirror on him: the shakedown comes first, one line, and the death card follows straight on
    IF([F("mirror_taken"), NF("shakedown_done"), HAS("steel_mirror")],
       [M("Six a.m., and the door bangs open before breakfast: shakedown. Kroll goes through the bunk, then through me."), SHAKEDOWN_DEATH],
       _MORNING_LINES),
)
# When the morning is over the tray has gone back and the slip's news is old, whatever he did: the flags that only
# matter in the morning are put back, so a day's leftovers never split the rest of it in two (the soft-lock proof
# counts every combination of flags; this halves it more than once). ate_chow likewise only matters in the evening,
# and at lights out the door is done for the day whether he went out or not (went_out).
SLEEP_TIGHT = "\"Sleep tight, Mulvaney.\""   # Kroll's words: the first lights out, the torch on the dummy (one clip); Gus pictures them at the gate
MORNING_OVER = [SS("tray", "eaten"), SF("slip_day", "old"), SF("shoes_paying", "false")]
LIGHTS_OUT = [
    *DAY.to("night"), SF("went_out", "true"), HIDE("tray"), HIDE("shoes_face"), *MORNING_OVER, SF("ate_chow", "false"),
    VIEW("cell_night"), LIE,   # the room comes up with him already lying there
    M("Lights out. The bulb dies with a tick, and the floodlight outside draws one cold stripe across the floor."),
    # the first night, Kroll passes the door with the words he says at the end (the motif: the torch on the bunk, the gate)
    # (the flag is set at the next wake, WAKE: a deed beside the line would run before the talk reads it)
    IF([NF("heard_sleep_tight")], [M(SLEEP_TIGHT, sfx="kroll_round", speaker="Kroll")]),
    IF([F("mirror_taken"), NF("shakedown_done")], [
        M("Then a whisper, passed cell to cell down the tier: \"Shakedown at breakfast. Kroll's looking for a mirror.\" Whatever I've got, it had better not be on me.")]),
]

# A night slept through from the bunk: the evening is over as at lights out, but no night room, no lines; WAKE follows
NIGHT_PASSES = [*DAY.to("night"), SF("went_out", "true"), HIDE("tray"), HIDE("shoes_face"), *MORNING_OVER, SF("ate_chow", "false")]

# Going to sleep: he lies down with his eyes open, shuts them a second later, the picture fades to black, the next
# part of the day happens in the dark, and the picture comes back with him still lying there; his eyes open after.
# (gus_lie_back's second frame is his eyes shut, picked by the eyes_shut flag: frame_when)
BEAT_ = kit.BEAT   # a sequence beat (advkit); pause_before() below marks a live-dialogue pause on a line
pause_before = voicekit.beat   # live dialogue: a real pause before this (voiced) line, with a sound in it (a cough down the pipe)
FADE = {"type": "visual_cue", "cue": "fade_to_black", "seconds": 1.5, "hold": 1.0, "fade_back": 1.5}
def fall_asleep(then, lying=False, morning=False):
    """Lie down (unless he is already lying there: `lying`), shut his eyes, fade, then `then`: timed from the moment
    he is lying (lie_down's `then`), so the bunk poses' seconds can change freely. `morning`: once his eyes open he
    gets up (the panel's round 17: lying flat, he took the pencil and the radio through a slot across the cell)."""
    awake = [SF("eyes_shut", "false"), *(get_up() if morning else [])]
    asleep = [DELAY(1.2, [SF("eyes_shut")]), DELAY(2.0, [FADE]), DELAY(3.6, [*then, LIE, DELAY(2.5, awake)])]
    return [SF("eyes_shut", "false"), *(asleep if lying else lie_in_bunk(asleep))]
TO_EVENING = [*DAY.to("evening"), SF("went_out", "true"), HIDE("tray"), HIDE("shoes_face"), *MORNING_OVER]
DOOR = {"sound": "door_clunk"}    # set_view through the cell door, either way: it clunks
def walk_out(then):
    """He walks to the door from wherever he stands (traverse from_here: the floor's own path at his walk pace, no walk
    at all if he's already there, and the walk frames stop the moment he arrives), then `then` (the room change).
    Owner, Dec 5 2026: the walk-out "never stops if I'm already on the right side of the room"."""
    walk = {"type": "traverse", "from_here": True, "path": [list(AT_DOOR[:2])], "sprite_set": "walk", "facing": AT_DOOR[2], "then": list(then)}
    # lying in the bunk (he wakes there): he gets up first, frame by frame, then walks
    return [IF([{"type": "is_hiding"}], [bunk_moves(BED_UP, then=[dict(STOP_HIDING), DELAY(STAND_HOLD, [copy.deepcopy(walk)])])], [walk])]
TO_YARD = [SF("went_out", "true"), HIDE("tray"), HIDE("shoes_face"), *MORNING_OVER, *walk_out([ARRIVE("yard", IN_YARD, **DOOR)])]

def forced_shower():
    """Shower day and he hasn't knocked: Kroll comes for him anyway, whatever he was doing (the owner's report: going
    to the bunk just "sent me to the shower"). Staged so the player sees and hears why: the slot bangs, Kroll's face
    fills the window and he calls it, the door clunks open and Gus walks to it from wherever he is (walk_out: no walk
    if he's already there), and once he's there the picture fades while Kroll marches him off. Input stays locked from
    the bang to the showers. It follows him (in_view false) because its last beat is the walk to the showers."""
    arrive = SEQ(
        BEAT_(M("Cuffs on, and Kroll walks me down the tier himself.", lock_input=True, position="top")),
        BEAT_({"type": "visual_cue", "cue": "fade_to_black", "seconds": 1.2, "hold": 0.8, "fade_back": 1.2}, after_voice=True, wait=0.2),
        BEAT_(HIDE("tray"), *MORNING_OVER, ARRIVE("showers", IN_SHOWERS, **DOOR), wait=1.4),   # the showers come up out of the black
        in_view=False)
    return [SEQ(
        BEAT_(SF("went_out", "true"),   # at once: a click in a gap between the lines can't call him twice
              HIDE("shoes_face"), SHOW("kroll_day_face"), SOUND("slot_clank")),
        BEAT_(M("\"Shower, Mulvaney. Hands through the slot.\"", lock_input=True, speaker="Kroll"), wait=0.8),
        BEAT_(HIDE("kroll_day_face"), SOUND("door_clunk"), *walk_out([arrive]), after_voice=True, wait=0.4),
        in_view=False)]

# ── Gus at the door: guards' faces fill the window while they talk ──
WINDOW_FACES = {"dunleavy_face": "Dunleavy", "kroll_face": "Kroll", "kroll_day_face": "Kroll", "shoes_face": "Shoes"}
def at_window(face, prompt, choices):
    """Shoes's face makes way for a guard's; every answer puts the guard's face away."""
    for ch in choices:
        ch["then"] = [HIDE(face)] + ch["then"]
    return [HIDE("shoes_face"), SHOW(face), DLG(prompt, choices, speaker=WINDOW_FACES[face])]

def kroll_at_window():
    """Kroll's day face fills the window for a few seconds (shower days, when he works the door)."""
    return [HIDE("shoes_face"), SHOW("kroll_day_face"), DELAY(4, [HIDE("kroll_day_face")])]

def bribe(lines, paid_with):
    """Gus at the slot, Dunleavy at the window for five seconds, then the deal."""
    return (one_hero_pose("gus_slot", 3) + [HIDE("shoes_face"), SHOW("dunleavy_face"), DELAY(5, [HIDE("dunleavy_face")])]
            + lines + [REM(paid_with), SF("bribed"), SCORE("bribe", 3)])

SMOKE_SLOW = "\"Yard's in ten minutes. I take a smoke. Twenty minutes. I smoke slow.\""   # Dunleavy, once he's paid
SHOES_MAGIC = "\"Listen to THAT. Mulvaney, you're a magician.\""
SHOES_STAMPS = "\"Twenty stamps. Don't spend it all on soup.\""
def said(ch, who="Gus", follow=False):
    """A spoken choice (CH words=/say=): its opening line is his, said aloud (message.speaker). follow: the talk goes
    on if he leaves the room (sequence in_view false: a state change in a later beat must never be lost)."""
    ch["then"][0]["beats"][0]["effects"][0]["speaker"] = who
    if follow:
        ch["then"][0]["in_view"] = False
    return ch

def shoes_return():
    """Shoes gets his radio back and pays in stamps: the deed at once, then his two lines as a sequence of their own
    (each waits for the voice before it), and if the stamps make Dunleavy due this very morning (he knows the debt),
    Shoes rolls on and Dunleavy takes the window (PAY_DUE; read without the stamps, so no line reads what the deed
    changed)."""
    due_after = [MORNING, YARD_DAY, NOT_OUT, NF("bribed"), ANY(HAS("ruiz_marker"), F("knows_debt"))]
    return [REM("fixed_radio"), ADD("stamp_book"), SF("radio_returned"), SCORE("radio_fixed", 2), SCORE("stamps", 1),
            SF("shoes_paying"),   # Shoes stays at the glass for his two lines (PAY_DUE waits for him)
            SEQ(BEAT_(M(SHOES_MAGIC, sfx="radio_sax", speaker="Shoes")),
                BEAT_(M(SHOES_STAMPS, sfx="slot_clank", speaker="Shoes"), after_voice=True),
                BEAT_(SF("shoes_paying", "false"), IF(due_after, [M("Shoes rolls his cart on. Before the slot's even shut, Dunleavy steps up to the glass."),
                                     M(DUNLEAVY_ASKS, speaker="Dunleavy")]), after_voice=True), in_view=False)]

# ── the line under the door ──
def send_order():
    return [M("I tie the order kite to the line, slide it under the door and give it a long flick toward D-13. Three tugs: got it.", sfx="slot_clank"),
            M("Five minutes later the line comes back with an answer: a strip of paper, all numbers. Preacher's reply. It starts 1:3:7."),
            REM("order_kite"), ADD("reply_kite"), SF("order_sent")]

# ── the spork folds double on any hard edge in the cell ──
def bend_spork(line):
    """The spork folded on a hard edge, said in that edge's own words (the round 12 skeptic: one sentence on every
    object read machine-made; the bunk's line names the fold in full)."""
    return I("use_item", [M(line), REM("spork"), ADD("bent_spork")], item="spork")

# ── into the wall: the crawl, the empty-bunk warning, then the death ──
def enter_chase():
    return IF([F("chase_lit")], [VIEW("chase")], [VIEW("chase_dark")])

def crawl_in():
    return [M("I look back at the bunk. The dummy's breathing. Well, it isn't, but it looks it. I get down on my belly and crawl into the dark."),
            *one_hero_pose("gus_crawl", 2.2, [enter_chase()])]

def count_off():
    return DIE("Count Off", "You crawled into the wall and left an empty bunk behind you. The 2 a.m. count found it in four seconds, and the sirens found you in four minutes. Leave someone in bed: someone with soap for a face and hair from the drain.")

def crawl_warning(verb, when):
    """One warning before the empty-bunk death: the second try is the death."""
    return I(verb, [M("I start to crawl in, then stop. The two a.m. count shines a light on every bunk, and mine's empty."), SF("crawl_warned")],
             when + [NF("crawl_warned")])

def into_the_wall(verbs, when=()):
    """Hand/Move into the open hole: crawl in if the dummy's in the bunk, else one warning, then the count finds the bunk empty."""
    when = list(when)
    out = []
    for verb in verbs:
        out += [I(verb, crawl_in(), when + [ST("bunk", "dummy")]), crawl_warning(verb, when), I(verb, count_off(), when)]
    return out

# ── the tunnel lights up ──
# the recorded words (r_chase_hole_1), then the valve wheel in a line of its own: a reworded line loses its clip
PENLIGHT_LINE = ("Click. The penlight's beam swings round a brick tunnel. Sweating pipes. To the left, an old iron gate with a padlock,"
                 " and beyond it a cold draft and, very faint, gray light. To the right, steam, and an orange glow.")
VALVE_LINE = "Up on the left-hand pipe, a rusted valve wheel, stenciled BOILER RETURN."
LIT = [SF("chase_lit"), SCORE("lit", 1)]
def light_up(deeds=True):
    return [M(PENLIGHT_LINE), M(VALVE_LINE), *(LIT if deeds else []), VIEW("chase")]

def lit_after(line):
    """A line said in the dark, then the light: the beam, the room lit and its words once the line is said (after_said: its
    voice, or its reading time). The deeds go first (a later beat holds only words and staging): leaving by the hole
    mid-line, he comes back to the lit tunnel."""
    return SEQ(BEAT_(M(line), *LIT), after_said(line, *light_up(deeds=False), gap=0.3))

def wet_fingers_warning(spork):
    return I("use_item", [M("I reach up toward the cage and my wet fingers tingle before I even touch it. Every hair on my arm stands up. ...No. Not that."), SF("light_warned")],
             [NF("light_warned")], item=spork)


# Between the two saw stages, Kroll's torch always comes by once (the patrol keeps coming for anyone who dawdles):
# with the dummy in the bunk it takes the light while Gus kneels in the dark beside the bowl (the picture matches the
# words: the panel's round 8); without it, the line still warns him to cover the bunk. A beat of the saw's sequence,
# after its lines, so the saw pose has ended before he moves.
# The torch itself (the panel's round 10): its pool of light (build_idle_life.py torch_spot) comes in under the door
# window, walks across the floor and up the bunk, and stops on the dummy's hair as the line says; when Kroll moves on
# it slides back toward the door and fades. Bottom-centre points, 960x720.
TORCH_IN = [(740, 690), (560, 668), (430, 640), (340, 540), (318, 423)]
TORCH_OUT = [(318, 423), (430, 560), (600, 660)]
def kroll_torch():
    return [IF([INV("cell_night"), ST("vent_grille", "half")], [IF([ST("bunk", "dummy")], [SEQ(
        BEAT_(SOUND("kroll_round"), SHOW("kroll_face"), SHOW("torch_spot"), MOVE_OBJ("torch_spot", TORCH_IN, 3.2),
              {"type": "start_hiding", "object": "gus_kneel_talk", "at": {"x": 560, "y": 612, "facing": "right"}},
              M("Keys. Boots. I flatten myself into the dark beside the bowl. The torch hits the window and walks across the bunk... across the hair from the drain... and stops.", lock_input=True)),
        BEAT_(M(SLEEP_TIGHT, sfx="kroll_round", lock_input=True, speaker="Kroll"),
              after_voice=True, wait=0.5),
        BEAT_(HIDE("kroll_face"), MOVE_OBJ("torch_spot", TORCH_OUT, 0.9, hide_at_end=True, fade_out=0.6),
              M("I breathe for the first time in a minute. Flush. Saw."), after_voice=True, wait=0.5),
        BEAT_(dict(STOP_HIDING), after_voice=True, wait=0.3), in_view=False)],
        [SOUND("kroll_round"), M("Keys, far down the tier. The count's coming round, and my bunk is empty. Somebody had better be in it when he gets here.")])])]

# ═════════════════════════════════════════════════════════════════════════
# 2. THE ROOMS
# ═════════════════════════════════════════════════════════════════════════
def view(id, name, floor, start, objs, hints, bg=None, facing="down", depth_scale=None, on_enter=None):
    walk = {"floor": floor}
    if depth_scale:
        walk["depth_scale"] = depth_scale
    bg = bg or id
    v = {"id": id, "walk_area": walk, "character": {"x": start[0], "y": start[1], "facing": facing, "sprite_set": "idle"},
         "name": name, "background_key": bg, "background_file": f"backgrounds/{bg}.webp", "objects": objs}
    if on_enter:
        v["on_enter"] = on_enter
    v["hints"] = hints
    return v
V = {}

# Floors are open floor only (CLAUDE.md rule 16). They come from the painted floor masks (scripts/build_floors.py ->
# scripts/floors.json, put on the views after they are built, below); a view is made with no floor of its own.
# ── THE CELL ─────────────────────────────────────────────────────────────
WINDOW_LOOK = "A window exactly four inches wide. Sky, a strip of it. Somewhere past that: a marsh, a river, and Danny, who writes every month to say sorry. I never write back."
DOOR_LOOK = "Half an inch of riveted steel. A wired-glass window, a food slot, and a gap underneath you could slide a letter through. Or a line."
DOOR_FIRST = [IF([NF("door_seen")], [M(DOOR_LOOK)]), SF("door_seen")]   # the description, the first Look only
# the obvious tries with the hacksaw (the panel's round 10): the door and its window and slot, the yard's cage, the shower bars
SAW_THE_DOOR = [I("use_item", M("Half an inch of riveted steel, ten feet from Kroll's desk? The grille's the soft spot, and Preacher already did half the work."), item=x)
                for x in ("hacksaw_blade", "wrapped_blade")]
SAW_THE_CAGE = [I("use_item", M("Saw the cage in broad daylight, with Dunleavy right there? Tonight. Through the wall."), item=x)
                for x in ("hacksaw_blade", "wrapped_blade")]
add(obj("cell_door", "Cell Door", "Riveted steel, painted the green of old hospitals.", 788, 70, 95, 592, [
    bend_spork("I wedge the handle in the door frame and lean till it gives. Plastic folded on itself: now it'll turn a screw."),
    # the door says when it opens (the way out of the cell must never be a guess)
    # the door's description once (door_seen), then only what it says about today
    *[I("look", [*copy.deepcopy(DOOR_FIRST), M(line)], [INV("cell")] + when) for when, line in (
        ([MORNING, YARD_DAY, NOT_OUT], "Out on the tier, Dunleavy's keys are jingling: yard hour. If I want my hour of sky, I knock."),
        ([MORNING, SHOWER_DAY, NOT_OUT], "Somewhere out there Kroll's waiting to march D-Block to the showers. One knock and he comes for me. He'll enjoy it more than I will."),
        ([EVENING, F("chow_privilege"), NF("chow_left", "0"), NF("ate_chow")], "Step-down hour. One knock, and somebody walks me to the chow hall."))],
    I("look", [*copy.deepcopy(DOOR_FIRST), M("It's opened for me once today. It won't again till morning.")], [INV("cell"), F("went_out")]),
    I("look", [M(DOOR_LOOK), SF("door_seen")], [INV("cell"), NF("door_seen")]),
    I("look", M("Steel, a window, a slot, and a gap under it."), [INV("cell")]),
    I("look", M("In the dark the door is just a black slab with a thin yellow line under it. Footsteps go past every hour, on the hour.")),
    # morning: the hour out
    *same_as(I("hand", forced_shower(), [MORNING, SHOWER_DAY, NOT_OUT]), "talk", "move"),
    *same_as(I("hand", at_window("dunleavy_face", "\"Yard, Mulvaney. You want your hour or not?\"", [
        CH("Yard. Yes. Fresh air.", [M("\"Hands through the slot.\"", sfx="cuffs"), *TO_YARD]),
        CH("Not today.", [M("\"Suit yourself.\"", sfx="slot_clank"), *TO_EVENING]),
    ]), [MORNING, YARD_DAY, NOT_OUT]), "talk", "move"),
    # evening: step-down chow
    *same_as(I("hand", at_window("dunleavy_face", "\"Chow, Mulvaney. Step-down. You coming or not?\"", [
        CH("Coming.", [IF([ANY(HAS("hacksaw_blade"), HAS("wrapped_blade"), HAS("penlight"))],   # the drop never goes through the wand (round 17)
                          [M("First the sock goes behind the bowl, blades and all. That arch out there sings at steel. I'll fish it out when I'm back.")]),
                       M("Cuffs through the slot, the long walk past the other cells, a sally port, two buzzing doors, and then: the chow hall. Step-down shift: a few steel tables, a handful of men, and every one of them clocking the new guy.", sfx="slot_clank"),
            IF([F("chow_left", "3")], [SF("chow_left", "2")], [IF([F("chow_left", "2")], [SF("chow_left", "1")], [SF("chow_left", "0")])]),
            SF("ate_chow"), *walk_out([ARRIVE("chow_hall", IN_CHOW, **DOOR)])]),
        CH("Not tonight.", [M("\"Suit yourself. Knock before the bell if you change your mind.\"")]),
    ]), [EVENING, F("chow_privilege"), NF("chow_left", "0"), NF("ate_chow")]), "talk", "move"),
    # night: Kroll
    I("talk", at_window("kroll_face", "\"Something to say, Mulvaney?\"", [
        CH("No, Sergeant.", [M("\"Didn't think so.\"", sfx="kroll_round")]),
        # one near miss first, like every other death (the panel's round 8)
        CH("Tell him what you really think of him.", [M("\"Nothing, Sergeant.\"", speaker="Gus"), DELAY(0.1, [M("\"That's what I thought.\"", sfx="kroll_round")]),
            SF("kroll_jab_warned")], [NF("kroll_jab_warned")]),
        CH("Tell him what you really think of him. All of it.", [DIE("Extended Stay",
            "You told Sergeant Kroll exactly what you thought of him, in detail, with gestures. Your sixty days became a hundred and twenty, and the escape plan grew a beard. Some thoughts are better left as thoughts.")], [F("kroll_jab_warned")]),
    ]), [NIGHT]),
    I("hand", M("I bang on the door. Somewhere down the tier, Kroll laughs. I stop banging.", sfx="door_bang"), [NIGHT]),
    I("hand", M("Nobody's opening that door again till the morning count."), [F("went_out")]),
    I("talk", M("\"Hello?\" Nobody. The tier only talks back in the mornings.")),
    I("move", M("Nobody's opening that door again till the morning count. The bunk's the quickest way to tomorrow."), [ANY(F("went_out"), NIGHT)]),
    I("move", M("I'd need the door to open for that. The door has opinions.")),
    # buying Dunleavy (Kroll won't be bought)
    I("use_item", [*kroll_at_window(), M("\"Bribing an officer, Mulvaney? Put that away before I write it down.\""), M("Kroll doesn't take stamps. Kroll takes names.")], [MORNING, SHOWER_DAY], item="stamp_book"),
    I("use_item", bribe([M("\"Twenty stamps, a down payment. A friend outside wires Ruiz the other two-eighty by Friday.\"", sfx="slot_clank", speaker="Gus"),
                         M(SMOKE_SLOW)], "stamp_book"),
      [MORNING, YARD_DAY, F("knows_debt")], item="stamp_book"),
    I("use_item", bribe([M("\"Ruiz... cleared it?\"", sfx="slot_clank"), M("\"Courtesy of D-14.\"", speaker="Gus"),
                         M(SMOKE_SLOW)], "ruiz_marker"),
      [MORNING, YARD_DAY], item="ruiz_marker"),
    I("use_item", [*kroll_at_window(), M("It's Kroll on the door today. The marker's for Dunleavy's eyes only.")], [MORNING, SHOWER_DAY], item="ruiz_marker"),
    I("use_item", M("Dunleavy does the mornings on yard days. I'll show him then."), item="ruiz_marker"),
    I("use_item", M("Offering a guard stamps out of nowhere is a write-up waiting to happen. I need to know he's hungry first."), [MORNING, NF("knows_debt")], item="stamp_book"),
    I("use_item", M("There's nobody at the window to take them. Mornings, the guards come by."), item="stamp_book"),
    *[I("use_item", M("Shoes's radio goes back to Shoes, through the slot, when he brings breakfast. Mornings."), item=x) for x in ("broken_radio", "cleaned_radio", "fixed_radio")],
    *SAW_THE_DOOR,
], walk_to=AT_DOOR))

# The window's Look says who is in it: whoever's face is shown now (object_visible), first match; with no face in it,
# the plain tier. Shoes's face goes away whenever a guard takes the glass (at_window, kroll_at_window, bribe, the yard
# call) and stays away for the morning, so his Look is never time alone. Faces have no close-up (closeup_on_look).
add(obj("door_window", "Door Window", "A narrow pane of wired glass.", 816, 141, 34, 159, [
    I("look", M("Kroll's face hangs in the dark glass, lit from below by his own flashlight."), [SHOWN("kroll_face")]),
    I("look", M("Kroll, at the glass. He looks at me the way he looks at a spill on the tier."), [SHOWN("kroll_day_face")]),
    I("look", M("Dunleavy's face fills the glass. Whatever he came to say, he's saying it to me."), [SHOWN("dunleavy_face")]),
    I("look", [M("Through the wired glass: Shoes, grinning, with his cart."), M("\"Morning, D-14!\"", speaker="Shoes")], [MORNING, NOT_OUT, SHOWN("shoes_face")]),
    I("look", M("Through the wired glass: a strip of tier, a mop bucket, a CO's back going away. The world, in a slot."), [INV("cell")]),
    I("look", M("The tier is dark except for the night lamp. Every hour the count goes by: a flashlight in the window, a grunt, gone.")),
    I("hand", M("Wired glass. You could hit it with a chair for a week. You'd need a week, and a chair.")),
    I("talk", M("I fog the glass and draw a little sun in it. Morale.")),
    *copy.deepcopy(SAW_THE_DOOR),
]))

add(obj("shoes_face", "Shoes", "Shoes, the trusty, at the window with his food cart.", 835, 288, 10, 123, [
    # one-time mornings: his radio went to Ruiz; the morning after the sock
    I("talk", [M("\"Heard my radio's playing in Ruiz's cell. Hope it bought you something good, D-14.\"", sfx="slot_clank"),
               M("\"I owe you a saxophone, Shoes.\"", speaker="Gus"), M("\"You owe me a whole band, D-14.\""), SF("shoes_heard")],
      [MORNING, F("marker_given"), NF("radio_returned"), NF("shoes_heard")]),
    I("talk", [M("\"Extra butter today, D-14. Don't ask. For the road. Whatever road.\"", sfx="slot_clank"), SF("shoes_bye")],
      [MORNING, F("sock_got"), NF("shoes_bye"), F("marker_given"), NF("radio_returned")]),
    I("talk", [M("\"You look like a man with weekend plans, D-14. For the road. Whatever road.\"", sfx="slot_clank"), SF("shoes_bye")],
      [MORNING, F("sock_got"), NF("shoes_bye")]),
    I("look", M("Darnell \"Shoes\" Pruitt: trusty, food-cart pilot, the only man on this tier who smiles before noon. \"Shoes\" because he's resoled half the tier with tire rubber.")),
    # the pencil and the radio are offered once Gus has a reason to want them (Preacher's kite, read): asked for when they
    # mean something, and the first day's proof stays small (no chow hall before the plan exists)
    I("talk", [DLG("\"Morning, D-14! Oatmeal, coffee-flavored water, and the finest butter in the county. No music, though. My radio died. What you need?\"", speaker="Shoes", choices=[
        CH("Got a pencil?", [M("\"For you? Writing your mama? Bring it back when you're famous.\"", sfx="slot_clank"), ADD("pencil_stub"), SF("pencil_given")], [NF("pencil_given"), F("kite_read")]),
        CH("Your radio died?", [M("\"Died on me Tuesday. Night shift without music, man, it's just me and the moths. You were a mechanic, right? Fix that and I'll make it worth your while.\"", sfx="slot_clank"), ADD("broken_radio"), SF("radio_given")], [NF("radio_given"), F("kite_read")]),
        # he says it aloud, then Shoes answers once he has (a spoken choice: c_shoes_face_radio is still to record)
        said(CH("Here's your radio. Fixed.", shoes_return(), [HAS("fixed_radio")], words="\"Here's your radio. Fixed.\""), follow=True),
        CH("Any news on the tier?", [IF([F("chow_privilege", "false"), F("kite_read")], [
            M("\"Want out of here evenings? Fill out a request form, step-down program. Evening chow with real people. Nobody on this tier ever asks, so nobody ever says no.\"")], [RANDOM(
            "\"Dunleavy's in a mood. Owes somebody, is what I hear. Man jumps every time his phone buzzes.\"",
            "\"Kroll wrote up D-9 for humming. HUMMING, man.\"",
            "\"Old man next door to you, Preacher? Knows this building better than the architect did.\"")])]),
        CH("See you, Shoes.", [M("\"Keep your head up, D-14.\"")]),
    ])], [MORNING]),
    I("use_item", one_hero_pose("gus_slot", 3) + shoes_return(), item="fixed_radio"),
    I("use_item", M("\"Still dead, man. Them contacts are green as a frog.\"", sfx="slot_clank"), item="broken_radio"),
    I("use_item", [M("\"Getting there? It still don't play.\"", sfx="slot_clank"), M("That snapped tab, then.")], item="cleaned_radio"),
    I("hand", M("I wave. He waves back with a ladle.", sfx="pipe_knock")),   # his ladle taps the glass
], visible=True, color=PERSON, sprite=sp("face_shoes", 5, 47, 10, 2, hit_min=60), walk_to=AT_DOOR,
    visible_when=[NOT_PAY_DUE]))   # Dunleavy's face takes the window while he's due to be paid (dunleavy_waiting)

# the slot sits in the middle of the door: at the hours the door opens, a Hand on it is a knock on the door
DOOR_HOURS = [copy.deepcopy(i) for i in the("cell_door")["interactions"] if i["verb"] == "hand" and i.get("when") and i["when"][0] in (MORNING, EVENING)]
assert len(DOOR_HOURS) == 3, len(DOOR_HOURS)
add(obj("food_slot", "Food Slot", "A steel flap at waist height.", 807, 339, 51, 74, [
    I("look", M("The food slot. In the Hole, everything comes through it: food, mail, cuffs. It's the only door that opens.")),
    *DOOR_HOURS,
    I("hand", M("Shut and locked from the outside. It opens when they want it to.")),
    I("talk", M("I put my mouth to the slot. \"Hello?\" It smells of oatmeal and despair.")),
    I("use_item", shoes_return(), [MORNING, NOT_OUT, SHOWN("shoes_face")], item="fixed_radio"),   # only while he's at the glass
    I("use_item", M("Shoes is the man to give that to, and he only comes by with breakfast."), item="fixed_radio"),
    *copy.deepcopy(SAW_THE_DOOR),
], walk_to=AT_DOOR))

# The open slot's picture (build_props.py food_slot_open) takes no clicks: the tray's own hotspot is only the painted tray
# at the bottom of the opening, so a click on it walks him to the door, side-on to the slot (owner: never his back to
# us, never up by the toilet). Shown exactly while the tray is (visible_with).
add(obj("tray_slot", "Food Slot", "The food slot, open.", 796, 464, 152, 115, [],
        color=ITEMC, sprite=sp("food_slot_open", 304, 228, scale=0.5, filter="none", pass_through=True), visible_with="tray"))
add(obj("tray", "Breakfast Tray", "A gray plastic tray on the open slot.", 730, 384, 140, 64, [
    I("look", M("Oatmeal, a styrofoam cup of something that was coffee in another life, a plastic spork, and a butter pat in foil."), [ST("tray", "full")]),
    # he eats at the slot side-on, facing it, then turns to face us as he talks (owner: never his back to us)
    I("hand", [SEQ(BEAT_([M("I eat the oatmeal standing up. It doesn't fight back. I keep the cup, the spork and the foil: in here, everything is something else waiting to happen."),
                          ADD("styrofoam_cup"), ADD("spork"), ADD("butter_foil"), SF("tray_kept"), SS("tray", "eaten"), HIDE("tray")]),
                   BEAT_(FACE_US, wait=1.0))], [NF("tray_kept")]),
    I("hand", [SEQ(BEAT_([M("Oatmeal again. I eat it. The tray goes back through the slot.", sfx="slot_clank"), SS("tray", "eaten"), HIDE("tray")]),
                   BEAT_(FACE_US, wait=1.0))]),
    I("talk", M("\"Thank you, oatmeal.\" Manners cost nothing in here. Nothing does.")),
], state="full", color=ITEMC, walk_to=AT_DOOR))
# Shoes himself through the open slot (build_props.py shoes_in_slot): his shirt tail, belt and trousers fill the opening
# while his face is at the window, while the slot is open with breakfast in it (visible_with, visible_when).
add(obj("shoes_body", "Shoes", "Shoes's belt buckle, through the food slot.", 832, 466.7, 36, 70, [
    I("look", M("Shoes's belt buckle, at slot height. That's the whole view, most mornings.")),
], color=PERSON, sprite=sp("shoes_in_slot", 18, 53, pass_through=True), visible_with="shoes_face",
    visible_when=[ST("tray", "full")]))
# The guards who come to the window while the slot is open get the same: a uniform through the opening, not a gap
# under a floating face (owner, Dec 5 2026; build_props.py guards_in_slot).
for _g, _face, _name, _look in (("kroll", "kroll_day_face", "Kroll", "Kroll's belt and a ring of keys, through the food slot."),
                                ("dunleavy", "dunleavy_face", "Dunleavy", "Dunleavy's shirt buttons, through the food slot.")):
    add(obj(f"{_g}_body", _name, f"{_name}, through the food slot.", 832, 466.7, 36, 70, [
        I("look", M(_look)),
    ], color=PERSON, sprite=sp(f"{_g}_in_slot", 18, 53, pass_through=True), visible_with=_face,
        visible_when=[ST("tray", "full")]))

add(obj("door_gap", "Gap Under the Door", "A dark half-inch under the door.", 770, 580, 125, 115, [
    I("look", M("Half an inch of air under the door. Enough for a letter. Enough for a line, if you had one.")),
    I("hand", M("I slide my fingers under. Cold concrete and somebody's lost button.")),
    I("talk", M("I whisper under the door. A cockroach leaves, offended.")),
    *[I("use_item", one_hero_pose("gus_crouch", 3) + send_order(), [HAS("order_kite")], item=line) for line in LINES],
    *[I("use_item", one_hero_pose("gus_crouch", 3) + [M("I slide the line under the door and flick it toward D-13. A pause. Three tugs. I reel in, slow, and a folded paper triangle comes in on the pawn. A kite.", sfx="slot_clank"),
                                             ADD("kite"), SF("kite_received")], [F("met_preacher"), NF("kite_received")], item=line) for line in LINES],
    *[i for line in LINES for i in (
        I("use_item", M("Preacher's got my order. The rest happens in the yard."), [F("order_sent")], item=line),
        I("use_item", M("I flick the line out. Nothing comes back. Preacher's got nothing more to say until I've done my part."), [F("met_preacher")], item=line))],
    *[I("use_item", M("I flick the line out under the door. It comes back with lint and nothing else. Out there, they don't know to tie anything on. Yet."), item=line) for line in LINES],
    I("use_item", one_hero_pose("gus_crouch", 3) + send_order(), [ANY(HAS("fishing_line"), HAS("hook_line"))], item="order_kite"),
    I("use_item", M("Sending it needs a line to carry it. I'll tie it on and flick it under."), item="order_kite"),
    I("use_item", M("A thread alone just lies there. It needs a weight to travel."), item="blanket_thread"),
    I("use_item", M("Send his own kite back? He wrote it. My job is to read it, and then answer."), item="kite"),
    I("use_item", M("That's Preacher's answer. Sending it back to him won't make it any easier to read."), item="reply_kite"),
    I("use_item", [SEQ(BEAT_(M("\"I'll see it into the mail sack myself, son.\"", sfx="pipe_knock", speaker="Preacher"),
                             REM("danny_letter"), SF("letter_sent"), SCORE("letter", 2)),
                       after_said("\"I'll see it into the mail sack myself, son.\"", M("\"Your brother's a lucky man, son. Go on, now.\"", speaker="Preacher"), gap=0.5))],
      [ANY(HAS("fishing_line"), HAS("hook_line"))], item="danny_letter"),
    I("use_item", M("Preacher can get a letter into the mail. Getting it to Preacher needs the line."), item="danny_letter"),
], walk_to=AT_DOOR))

def bunk_night_choices(lying=False):
    """The bunk's question at night. `lying`: he is already lying in it (the bunk or blanket clicked from the bunk, in
    place), so he stays put unless he chooses to sleep."""
    sleep_lines = [IF([ANY(ST("vent_grille", "cut"), ST("vent_grille", "open"))],
            [M("I fit the cut grille back into its hole so it looks bolted from the door, lie down, and sleep like a man with plans.")],
            [IF([ST("vent_grille", "half")],
                [M("Two bolts cut, two to go. I push the grille square so it looks untouched, lie down, and dream about hacksaws.")],
                [M("I lie down. The count goes past twice. Then it's morning, because it always is.")])])]
    if lying:
        return [CH("Keep my ears open.", [M("I stay where I am, eyes open. Pipes ticking, the tier breathing, keys somewhere far off.")]),
                CH("Sleep till morning.", [*sleep_lines, *fall_asleep(WAKE, lying=True, morning=True)]),
                CH("Not yet.", [M("Not yet. I lie still and listen.")])]
    return [CH("Lie down and keep my ears open.", [M("I lie on my back with my eyes open. Pipes ticking, the tier breathing, keys somewhere far off. I can be up in one step."), *IN_BED]),
            CH("Sleep till morning.", [*sleep_lines, *fall_asleep(WAKE, morning=True)]),
            CH("Not yet.", [M("Not yet. The night's young, and so am I. Relatively.")])]
# Lying in the bunk at night, a Hand on the bunk or the blanket asks its question where he lies (interaction.in_place):
# no getting up, no walk (the owner's call, Dec 5 2026). Sleep fades from where he lies; anything else leaves him there.
LYING = {"type": "is_hiding", "object": "gus_lie_back"}
# the night before the shakedown with the mirror still on him, the question says so (Sleep till morning is the Shakedown)
NIGHT_PROMPT = "Lights out. The bunk."
MIRROR_PROMPT = "Lights out. The bunk. Kroll's shaking the cell down at breakfast, and that mirror's still down my jumpsuit."
MIRROR_ON = [F("mirror_taken"), NF("shakedown_done"), HAS("steel_mirror")]
BUNK_IN_PLACE = [I("hand", DLG(MIRROR_PROMPT, bunk_night_choices(lying=True)), [INV("cell_night"), LYING, *MIRROR_ON], in_place=True),
                 I("hand", DLG(NIGHT_PROMPT, bunk_night_choices(lying=True)), [INV("cell_night"), LYING], in_place=True)]

add(obj("bunk", "Bunk", "A steel bunk bolted to the wall.", 42, 403, 317, 197, [
    *BUNK_IN_PLACE,
    # Kroll's round: into the bunk before his light comes by (with the dummy in it, Kroll's light finds a sleeper anyway)
    I("hand", M("Somebody's already asleep in my bunk, and he's a better sleeper than me. I stand dead still in the shadow and let Kroll's light find him."), [KROLL_NEAR, ST("bunk", "dummy")]),
    I("hand", [IF([ST("vent_grille", "open")], [M("I set the grille back in its hole."), SS("vent_grille", "cut"), HIDE("grille_hole")]),
               M("I'm under the blanket before the keys reach my door. Breathe slow. Snore a little."), *IN_BED], [KROLL_NEAR]),
    I("look", M("The bunk: a two-inch mattress on a steel shelf. The gray blanket's folded at its foot, hem coming loose."), [INV("cell"), NF("thread_taken")]),
    I("look", M("The bunk. A steel shelf with a two-inch mattress, bolted to the wall like everything else in here that might wander off."), [INV("cell")]),
    I("look", M("The bunk, with a lumpy someone asleep under the blanket. He looks peaceful. He looks like me, if I was made of soap."), [ST("bunk", "dummy")]),
    I("look", M("My bunk, striped by the floodlight. Sleep is the only thing in here that makes time go faster.")),
    # day
    I("hand", forced_shower(), [MORNING, SHOWER_DAY, NOT_OUT]),
    I("hand", DLG("The bunk. Lie down now and that's today done. Yard one day, showers the next: whatever I miss comes round again.", [
        CH("Sleep, and wake up in the night.", [RANDOM(
            "I lie down and count the ceiling cracks. There are 212. Eventually the lights go out.",
            "I lie down and plan the cheeseburger. Lettuce, no lettuce. I'm still deciding when the lights go out.",
            "I lie down and listen to Preacher's pipes. A hymn, a cough, a hymn. Then the lights go out.",
            "I lie down and do the maths on sixty days. It doesn't get shorter. The lights go out anyway."), *fall_asleep(LIGHTS_OUT)]),
        # skip the night (owner, Dec 5 2026: "an option of skipping the night or waking up in the middle of the night"):
        # nothing at night is once-only, every night comes round again; but not with the mirror on him before the
        # shakedown, when the night's whispered warning is what saves him
        CH("Sleep right through to morning.", [RANDOM(
            "I lie down and I'm gone before the lights are. No count, no keys, no dreams. Then breakfast.",
            "I lie down, shut my eyes and let the whole night go by without me. In here that's a holiday."),
            *fall_asleep([*NIGHT_PASSES, *WAKE], morning=True)], [ANY(NF("mirror_taken"), F("shakedown_done"), NHAS("steel_mirror"))]),
        CH("Not yet.", [M("Not yet. There's still day left in this day, such as it is.")]),
    ]), [INV("cell")]),
    # night
    I("hand", [M("I pull the dummy out from under the blanket and tuck it under my arm. Not tonight, buddy."), SS("bunk", "empty"), HIDE("dummy_in_bunk"), ADD("dummy_head")], [ST("bunk", "dummy")]),
    # the night before the shakedown: one warning while the mirror's still on me, then morning finds it
    I("hand", [M("I lie down and the mirror digs into my ribs. Shakedown at breakfast. Kroll finds this in four seconds. It wants stashing somewhere he won't look."), SF("shake_warned")],
      [F("mirror_taken"), NF("shakedown_done"), HAS("steel_mirror"), NF("shake_warned")]),
    # at night the bunk asks: lie still (awake, safe from the count, up again with one step) or sleep the night away
    I("hand", DLG(MIRROR_PROMPT, bunk_night_choices()), MIRROR_ON),
    I("hand", DLG(NIGHT_PROMPT, bunk_night_choices())),
    I("talk", M("\"Goodnight, bunk.\" The bunk says nothing. The bunk has heard it all.")),
    I("use_item", [M("I hook the spork's handle under the bunk's steel lip and lean. It folds double into a flat, stiff little blade. Not a weapon. A screwdriver, if you squint."), REM("spork"), ADD("bent_spork")], item="spork"),
    I("use_item", [M("I tuck the head on the pillow, roll the blanket into a body under it and pull it up to the hair. Under the floodlight stripe it could be anybody. It has to be me."),
                   REM("dummy_head"), SS("bunk", "dummy"), SHOW("dummy_in_bunk"), SCORE("dummy", 3)], [INV("cell_night")], item="dummy_head"),
    I("use_item", M("In daylight Kroll would spot that in one look. It waits for lights out."), item="dummy_head"),
    I("use_item", M("Halfway there. A bald paper head in a bunk looks less like a sleeping man and more like a crime scene. It needs hair."), item="blank_head"),
], state="empty", walk_to=(BED_SPOT["x"], BED_SPOT["y"], BED_SPOT["facing"])))

add(obj("dummy_in_bunk", "Dummy", "A lumpy someone asleep under the blanket.", 210, 581.3, 317, 160, [
    I("look", M("He's got my hair. Well, somebody's hair. He'll do.")),
    I("hand", [M("I pull the dummy out from under the blanket and tuck it under my arm. Not tonight, buddy."), SS("bunk", "empty"), HIDE("dummy_in_bunk"), ADD("dummy_head")]),
    I("talk", M("\"Stay asleep, pal. Whatever they ask, you're me.\"", speaker="Gus")),
], visible=False, color=PERSON, sprite=sp("dummy_in_bunk", 624, 316, scale=0.5, filter="none")))

add(obj("blanket", "Wool Blanket", "A gray state-issue blanket, folded at the foot of the bunk.", 87, 459, 199, 71, [
    *kit.answers_like([
        *copy.deepcopy(BUNK_IN_PLACE),
        I("look", M("Gray wool, scratchy enough to sand furniture with. The hem's coming loose.")),
        I("hand", [M("I find the loose end in the hem and pull. And pull. A long gray thread unravels, ten feet if it's an inch."), ADD("blanket_thread"), SF("thread_taken")], [NF("thread_taken")]),
    ], [i for i in the("bunk")["interactions"] if i["verb"] == "hand"]),    # then it's the bunk: sleep, hide, the dummy (no copy its own answers shadow)
    I("talk", M("\"You and me, blanket. Sixty days.\"", speaker="Gus")),
]))

add(obj("bunk_sheet", "Sheet", "A thin white sheet over the mattress.", 240, 400, 110, 50, [
    I("look", M("A sheet, thin as the excuses in my file.")),
    I("hand", [M("I tear a long strip off the edge where the stitching's already gone. It'll be the first thing they ask about at inspection. Hopefully they never get to ask."), ADD("sheet_strip"), SF("strip_taken")], [NF("strip_taken")]),
    I("hand", M("One strip's plenty. Any more and I'm sleeping on a mattress cover and a prayer.")),
    I("talk", M("I am not talking to a sheet. Yet.")),
    *[I("use_item", M("Saw my own sheet? The stitching's already gone along the edge. My hands will do."), item=x) for x in ("hacksaw_blade", "wrapped_blade")],
]))

add(obj("slit_window", "Slit Window", "A window four inches wide.", 361, 86, 33, 172, [
    # the whole look once (Danny, then the sun-stripe clock); after that one short line that still tells the time.
    # Every Look also shows the window's close-up (closeup_on_look below), so a second Look zooms in too.
    *[I("look", [M(WINDOW_LOOK), M(clock), SF("window_seen")], [INV("cell"), when, NF("window_seen")]) for when, clock in (
        (MORNING, "Mornings it lays a stripe of sun on the floor by the toilet. By chow time the stripe's crawled over to the bunk. Best clock in the building."),
        (EVENING, "The sun's low: its stripe has crawled across the floor to the bunk. Chow soon, then the dark."))],
    I("look", M("Four inches of sky. Stripe by the toilet: morning."), [INV("cell"), MORNING]),
    I("look", M("Four inches of sky. Stripe on the bunk: evening."), [INV("cell")]),
    I("look", M("At night the perimeter floodlight pours one cold stripe through it, across the floor and over my bunk.")),
    I("hand", M("Four inches. Even my ambitions are wider than that.")),
    I("talk", M("\"Hello, sky.\" A gull answers. Rude.")),
    I("use_item", M("Four inches, facing a wall. The pines are only in sight from the yard."), item="steel_mirror"),
]))

# ── the book code: count the word yourself; a wrong count is harmless ──
KITE_TEXT = "\"THE BIRD FLIES WHEN THE WATCHER LOOKS AWAY, AND WHEN THE GUARD DOES TOO. WRITE WHAT YOU NEED.\""
REPLY_TEXT = "\"BIRDIE WATCHES EVERY YARD DAY. HE ANSWERS LIGHT WITH LIGHT.\""

def decode_kite():
    """Every word of the verse up to "snare" is a choice (the panel's round 11: a guess is a long shot, a count is
    sure; round 12: "the" too, so the list's length gives nothing away); a wrong count is free: he counts again."""
    # each miss in its own words (the round 12 skeptic: one refrain on nine lines read as a tic)
    wrong = {"Our": "Our: that's one. Not even close.", "soul": "Our, soul: that's two. Five short.",
             "is": "Our, soul, is: that's three. Slower, Gus.", "escaped": "Our, soul, is, escaped: that's four. Keep counting.",
             "as": "Our, soul, is, escaped, as: that's five. Warmer.", "a": "Our, soul, is, escaped, as, a: six. So close. One more word.",
             "out": "'Out' is the eighth. One too far.", "of": "'Of' is the ninth. Two too far. On my fingers this time.",
             "the": "'The' is the tenth. Way past. Start over at 'Our'."}
    def miss(word):
        return CH(f"\"{word}\"", [M(wrong[word])])
    return DLG("124:7:7. Only the Psalms run to 124. Verse 7: \"Our soul is escaped as a bird out of the snare of the fowlers.\" The seventh word is...", [
        *map(miss, ("Our", "soul", "is", "escaped", "as", "a")),
        CH("\"bird\"", [M("Bird. Then the next group, and the next, each verse with Preacher's faint pencil line under it. Twenty minutes of counting, and the kite reads:"),
                        M(KITE_TEXT, journal=True),
                        M("A bird that flies on cue isn't a bird: somebody outside has a toy. The watcher's a camera, I'd bet. The guard's a guard. And Preacher has a plan."),
                        IF([HAS("pencil_stub")], [M("And I've got a pencil.")], [M("I have a pencil problem.")]),
                        SF("kite_read"), SCORE("kite_read", 2)]),
        *map(miss, ("out", "of", "the")),
        CH("\"snare\"", [M("'Snare' is way past seven. I lost count somewhere.")]),
    ])

GENESIS_TEXT = "And God said, Let there be light: and there was light."
GENESIS_VERSE = f"Genesis 1:3, with Preacher's pencil line under it: \"{GENESIS_TEXT}\""
def decode_reply():
    """The second code tests the first: the reply names no book, so the player picks it (every book has a chapter
    one), then reads the verse in the Bible (its Look) and counts to the word (the panel's round 8)."""
    return DLG("Preacher's answer: 1:3:7. Chapter one, verse three, the seventh word. Every book in here has a chapter one. Where would a preacher start?", [
        CH("The Psalms again.", [M("Psalm 1:3: \"And he shall be like a tree planted by the rivers.\" Seventh word: planted. PLANTED WATCHES EVERY YARD DAY? No. And no pencil line under it.")]),
        # the word list opens as his line ends (the round 16 panel: the puzzle was solved, then the game stopped)
        CH("The first page: Genesis.", [SEQ(BEAT_(M("Genesis. Where else would a preacher start? Chapter one, verse three has his faint pencil line under it. I'll read the verse, then count."), SF("reply_book")),
                                            BEAT_(count_reply(), after_voice=True, wait=0.3))]),
        CH("The last page: Revelation.", [M("Revelation 1:3: \"Blessed is he that readeth.\" Seventh word: readeth. Blessed is he that readeth... no line under it. Preacher starts at the beginning.")]),
    ])

def count_reply():
    """The verse in the prompt itself (the panel's round 11), and every word of it up to "was" a choice, the second
    "and" and "there" labelled "(again)" (round 12: the list used to stop at the answer, which gave it away): a guess
    is a long shot, a count is sure; a wrong count is free."""
    return DLG(f"Genesis 1:3, underlined: \"{GENESIS_TEXT}\" The seventh word is...", [
        CH("\"And\"", [M("And: that's one. Seven's a lot further. Again.")]),
        CH("\"God\"", [M("God's the second word. Even He comes before seven. Again.")]),
        CH("\"said\"", [M("And, God, said. That's three. Preacher didn't count it out for me to rush it. Again.")]),
        CH("\"Let\"", [M("Let's the fourth. Three more. Again.")]),
        CH("\"there\"", [M("Close. There's a 'there' at five. Seven's further. Again.")]),
        CH("\"be\"", [M("'Be' is six. One more. Again.")]),
        CH("\"light\"", [M("Light. I count out the rest, slower, and get:"), M(REPLY_TEXT, journal=True),
                         M("Light with light. Something shiny, a yard day, and the sun. And nobody looking at me while I do it."),
                         SF("reply_read"), SCORE("reply_read", 1)]),
        CH("\"and\" (again)", [M("That's the eighth. Back one. Again.")]),
        CH("\"there\" (again)", [M("The second 'there' is the ninth. Too far. Again.")]),
        CH("\"was\"", [M("'Was' is the tenth. Way past. Again.")]),
    ])

add(obj("bible", "Bible", "A worn black Bible on the shelf.", 403, 274, 54, 34, [
    I("look", M(f"Preacher's Bible, open at the first page. {GENESIS_VERSE}"), [F("reply_book"), NF("reply_read")]),
    I("look", M("Preacher's Bible, the spine taped twice. Shoes slid it in the day before I arrived. \"From next door,\" he said. Pages dog-eared all over."), [F("met_preacher")]),
    I("look", M("A Bible, older than me, the spine taped twice. It was waiting on the shelf when I arrived. Pages dog-eared all over.")),
    I("hand", M(f"I open it at the first page. {GENESIS_VERSE}"), [F("reply_book"), NF("reply_read")]),
    I("hand", M("I flip through it. Somebody's underlined words all over, in pencil, very faintly. Not the holy ones. Just... words.")),
    I("talk", M("I read a verse out loud. Job, chapter 7: \"Am I a sea, or a whale, that thou settest a watch over me?\" Kroll would say yes.")),
    I("use_item", decode_kite(), [NF("kite_read")], item="kite"),
    I("use_item", M("I've read it. I could recite it: when the watcher looks away, and the guard does too."), item="kite"),
    I("use_item", count_reply(), [F("reply_book"), NF("reply_read")], item="reply_kite"),
    I("use_item", decode_reply(), [NF("reply_read")], item="reply_kite"),
    I("use_item", M("Light with light. I don't need the Good Book to remember that."), item="reply_kite"),
], walk_to=(420, 652, "up")))   # below the shelf, clear of the open grille's sprite (a Look from the door stopped him on it)

add(obj("chess_set", "Bread Chess Set", "A chess set molded out of bread.", 464, 272, 63, 35, [
    I("look", M("A chess set made of bread: chewed, molded and dried rock hard, the black pieces rubbed with pencil lead. Preacher's work. A lifetime of patience in thirty-two pieces."), [NF("pawn_taken"), F("met_preacher")]),
    I("look", M("A chess set made of bread: chewed, molded and dried rock hard, the black pieces rubbed with pencil lead. Somebody's work. Somebody with a lot of time."), [NF("pawn_taken")]),
    I("look", M("Thirty-one pieces now. The white side will have to manage.")),
    I("hand", [M("I pry a white pawn off the board. Hard as a pebble and about as heavy. Bread, aged in the Hole."), ADD("bread_pawn"), SF("pawn_taken")], [NF("pawn_taken")]),
    I("hand", M("I play a move against myself. I lose.")),
    I("talk", [M("\"Pawn to king four.\"", speaker="Gus"), M("\"...knight... bishop three...\"", speaker="Preacher")]),
]))

# The shelf's little things: a hotspot big enough to click (at least 30x36) and the drawn prop as a separate,
# click-through sprite (shelf_art() below), hidden with it when it's taken.
def shelf_art(oid, sprite_name, w, h, x, y, visible=True):
    return add(obj(f"{oid}_art", "", "", x, y, int(w * 2.0), int(h * 2.0 / 0.75), [], visible=visible,
                   sprite=sp(sprite_name, w, h, pass_through=True)))

def order_choice(written=lambda now: now):
    """The shopping list: each line of it is earned (the grille looked at, Preacher's tunnels heard). `written`: what
    the written order's effects become (the form's menu comes back after them: form_menu)."""
    return [
        CH("\"Two hacksaw blades. A light. A map of the tunnels under this floor.\"", written([M("I count out the words and fold it small. An order a man could escape with."), ADD("order_kite")]),
           [F("grille_known"), F("tunnels_known")]),
        CH("\"What I need to get out of here.\"", [
            IF([F("grille_known")], [M("I write \"two hacksaw blades\", for the bolts, and stop. A light? A map? Of what? I don't know what's under this floor. Preacher would.")],
               [M("I start writing and stop. Need for what? I haven't even had a proper look at what's between me and out.")])],
           [ANY(NF("grille_known"), NF("tunnels_known"))]),
        CH("\"A gun.\"", [M("I picture Preacher reading that. I picture his face. I rub it out. I'm not getting anybody shot over me.")]),
        CH("\"A cheeseburger.\"", [M("Tempting. So tempting. I rub it out. Escape first, cheeseburger second.")]),
    ]

LETTER_TEXT = "\"Danny. You were nineteen and I was the one with nothing to lose. We're even. Don't come looking. I'll find you.\" I fold it twice."
def form_menu(done=frozenset()):
    """The pencil on the form: what to write. After each thing written (the order, the step-down request, the letter)
    the menu comes back with what's left and "Nothing more." (the panel's round 11: no re-using the pencil for each),
    once its line has been said. `done`: the things written on the way here (each choice also hides itself by its own
    condition once written; `done` only keeps the build finite)."""
    def written(key, now, *between):
        """`now` (the deed and its line, the first beat), any lines `between`, each after the one before, then the
        menu again with `key` written."""
        said = [e["text"] for e in now if e.get("type") == "message"][-1:] + [m["text"] for m in between]
        return [SEQ(BEAT_(*now), *[after_said(prev, m) for prev, m in zip(said, between)],
                    after_said(said[-1], form_menu(done | {key}), gap=0.3))]
    choices = []
    if "order" not in done:
        choices.append(CH("On the back, in Preacher's book code: what I need from outside.",
                          [DLG("In the Good Book's numbers, I write:", order_choice(lambda now: written("order", now)))],
                          [F("kite_read"), NF("order_sent"), NHAS("order_kite")]))
    if "stepdown" not in done:
        choices.append(CH("On the front: OTHER. \"Request step-down program. Evening chow.\"", written("stepdown", [
            M("I fill it out in my best capitals and slide it under the door for the morning pickup. Good behavior required, the rule book says. Let's see if anybody reads the rule book.", sfx="slot_clank"),
            SF("chow_privilege", "pending")]), [F("chow_privilege", "false")]))
    if "letter" not in done:
        choices.append(CH("A letter to Danny. Tonight, I can finish it.", written("letter", [M(LETTER_TEXT), ADD("danny_letter"), SF("letter_written")],
                          M("I read it twice. Three lines. Two years and one night.")), [F("sock_got"), NF("letter_written")]))
    choices.append(CH("A letter to Danny.", [M("I get as far as \"Danny,\" and stop. Some things you say in person. I'm working on the in-person part.")], [NF("sock_got")]))
    if done:
        return DLG("The pencil's still sharp. Anything else?", choices + [CH("Nothing more.", [M("I tuck the pencil behind my ear.")])])
    return DLG("I lick the pencil and pull a form off the pad. What do I write?",
               choices + [CH("Nothing. Not yet.", [M("I put the pencil down. Blank paper is a promise. I'll keep it for now.")])])

add(obj("request_form", "Request Form", "A pad of inmate request forms.", 527, 263, 30, 36, [
    I("look", M("A pad of INMATE REQUEST forms: medical, dental, legal, other. They come back DENIED in the same handwriting every time. But the backs are blank, and blank paper in here is gold.")),
    I("hand", M("Paper, yes. I'll want the pencil on it."), [HAS("pencil_stub")]),
    I("hand", M("I'd need something to write with.")),
    I("talk", M("\"Dear Warden. Please.\" That's as far as anyone gets.")),
    I("use_item", form_menu(), item="pencil_stub"),
], color=ITEMC))
shelf_art("request_form", "shelf_form", 9, 11, 542, 296.7)

add(obj("wall_shelf", "Upper Shelf", "A second steel shelf bolted above the bunk.", 42, 242, 315, 77, [
    bend_spork("I lever the handle against the shelf lip. It bends double with a crack like a knuckle. Stiff enough to work a screw."),
    I("look", M("A second steel shelf over the bunk, for the cellmate they promised and never sent. It holds dust and a view of the ceiling.")),
    I("hand", M("Bolted to the wall at both ends. I hang off it for a pull-up. One. Let's call it one.")),
    I("talk", M("\"Nice to have the place to myself.\" Nobody argues.")),
]))

add(obj("toilet_paper_roll", "Toilet Paper", "A roll of gray toilet paper.", 557, 263, 30, 36, [
    I("look", M("One roll of state-issue toilet paper. Single ply, if they're being generous.")),
    I("hand", [M("I take the roll. Toilet paper's the one thing in here they hand out without counting."), ADD("toilet_paper"), HIDE("toilet_paper_roll"), HIDE("toilet_paper_roll_art")]),
    I("talk", M("I'm not that lonely.")),
], color=ITEMC))
shelf_art("toilet_paper_roll", "shelf_toilet_paper", 8, 9, 572, 296.7)

add(obj("toothpaste_tube", "Toothpaste", "A squeezed tube of toothpaste.", 605, 294, 30, 36, [
    I("look", M("A flattened tube of prison toothpaste. Gritty. Used for teeth, sticking posters up and, in an emergency, everything else.")),
    I("hand", [M("I take the toothpaste. Gritty stuff. Mildly abrasive, my old boss would've said. He cleaned battery terminals with it."), ADD("toothpaste"), HIDE("toothpaste_tube"), HIDE("toothpaste_tube_art")]),
    I("talk", M("\"Minty.\" Barely.")),
], color=ITEMC, walk_to=(600, 612, "up")))
shelf_art("toothpaste_tube", "shelf_toothpaste", 9, 6, 621, 331)

add(obj("vent_grille", "Floor Grille", "A rusted iron grille at the foot of the back wall.", 431, 427, 103, 79, [
    # it folds here too, as it says (the round 16 panel: every other hard edge folds it)
    I("use_item", [M("Plastic on rusted bolts? It just bends. ...Bends. Folded double, it'd be stiff enough for a screw, maybe."), REM("spork"), ADD("bent_spork")], item="spork"),
    # the long look once by day and once by night, then a short one that keeps its clue (a hacksaw; cover for the noise)
    I("look", [M("A rusted iron grille at floor level, four bolt heads, and around it the mortar's crumbling like old cake. Somebody started on it a long time ago. Steel bolts want a hacksaw."), SF("grille_known"), SF("grille_seen")], [ST("vent_grille", "bolted"), INV("cell"), NF("grille_seen")]),
    I("look", M("Four rusted bolts. Bolts want a hacksaw."), [ST("vent_grille", "bolted"), INV("cell")]),
    I("look", [M("The grille. Four bolts. In the dark I can hear the crawlspace breathing behind it. A saw on these bolts would carry the length of the tier, though, unless something louder covered it."), SF("grille_known"), SF("grille_seen_night")], [ST("vent_grille", "bolted"), NF("grille_seen_night")]),
    I("look", [M("Four bolts. A saw needs something louder covering it."), SF("grille_known")], [ST("vent_grille", "bolted")]),
    I("look", M("Two bolts cut, two still holding. Pushed square, it looks untouched from the door."), [ST("vent_grille", "half")]),
    I("look", M("The grille sits in its hole, cut clean through. From the door it looks bolted. From here it looks like a door."), [ST("vent_grille", "cut")]),
    I("look", M("A black square into the crawlspace. The 2 a.m. count shines a light on every bunk; whoever's in mine had better look asleep."), [ST("vent_grille", "open")]),
    I("hand", [M("Solid. Four bolts, and the old mortar crumbles under my nail. Bolts are the problem. Bolts need cutting."), SF("grille_known")], [ST("vent_grille", "bolted")]),
    I("hand", M("It shifts on two cut bolts and stops dead on the other two."), [ST("vent_grille", "half")]),
    I("hand", M("Kroll walks past every ten minutes in daylight. This waits for dark."), [ST("vent_grille", "cut"), INV("cell")]),
    I("hand", [M("I lift the cut grille out and lean it against the wall. Cold air pours out of the dark. It smells like river."), SS("vent_grille", "open"), SHOW("grille_hole")], [ST("vent_grille", "cut")]),
    *into_the_wall(["hand", "move"], [ST("vent_grille", "open")]),
    I("move", M("Not with Kroll strolling past. This waits for dark."), [ST("vent_grille", "cut"), INV("cell")]),
    I("move", M("It's cut. I need to lift it out first."), [ST("vent_grille", "cut")]),
    I("move", M("Through four bolts and a grille? Not without cutting something first.")),
    I("use_item", M("I shine it through the bars: brick, pipes, a draft that smells of river. The bolts don't care how well lit they are."), item="penlight"),
    I("talk", M("I whisper into the grille. The crawlspace whispers back. It's the pipes. I hope it's the pipes.")),
    I("use_item", M("In daylight, with Kroll walking past every ten minutes? Not a chance."), [INV("cell")], item="wrapped_blade"),
    I("use_item", M("In daylight, with Kroll walking past every ten minutes? Not a chance."), [INV("cell")], item="hacksaw_blade"),
    I("use_item", M("I try it bare and the blade bites my palm. I need something wrapped round it for a grip."), item="hacksaw_blade"),
    I("use_item", M("Keys on the tier. Not now. Not with the saw in my hand."), [KROLL_NEAR, SAWING], item="wrapped_blade"),
    I("use_item", [SEQ(
        BEAT_({"type": "start_hiding", "object": "gus_saw"}, SHOW("gus_saw"), SS("vent_grille", "half"),
              M("Preacher flushes. Flushes again. The pipes bang like a steel band, and under the racket I saw. Flush, saw, flush, saw.", sfx="flush", lock_input=True), SOUND("saw_rasp")),
        BEAT_(M("Two bolts. Two to go. My arm's on fire, and the count walks this tier every few minutes. Bunk covered, or me in it, when it does.", lock_input=True),
              after_voice=True, wait=0.5),
        BEAT_(HIDE("gus_saw"), dict(STOP_HIDING), *kroll_torch(), after_voice=True, wait=1.2),
        in_view=False)], [ST("vent_grille", "bolted"), F("cover")], item="wrapped_blade"),
    I("use_item", one_hero_pose("gus_saw", 4.5) + [
        M("Flush, saw, flush, saw. The last bolt goes with a tiny ping, and the grille is free in its frame.", sfx="flush"), SOUND("saw_rasp"),
        SS("vent_grille", "cut"), SCORE("grille_cut", 2)], [ST("vent_grille", "half"), F("cover")], item="wrapped_blade"),
    # one warning, then the death: the saw rings without Preacher's cover
    I("use_item", [M("I set the teeth on a bolt and draw once. It rings like a dinner bell. I freeze. Down the tier, a chair scrapes... then nothing.", sfx="saw_rasp"),
                   M("I need something louder than this saw. Preacher's pipes."), SF("saw_warned")], [SAWING, NF("saw_warned")], item="wrapped_blade"),
    I("use_item", DIE("Ring of Steel", "One stroke of a hacksaw on a steel bolt at 1 a.m. rings down the tier like a dropped tray. Sergeant Kroll was at your door before the second. Get somebody to make a racket first: a man who can flush on command, for instance."), [SAWING], item="wrapped_blade"),
    I("use_item", M("It's already cut."), item="wrapped_blade"),
    I("use_item", M("The spork bends against the bolts like it's apologizing."), item="bent_spork"),
    I("use_item", M("The mortar's already soft. Preacher saw to that. It's the bolts that need cutting."), item="steel_spoon"),
], state="bolted", walk_to=AT_GRILLE))

add(obj("grille_hole", "Hole in the Wall", "A black square into the crawlspace.", 518, 597.3, 222, 107, [
    I("look", M("A black square into the crawlspace. Cold air, the smell of the river, and the pipes ticking.")),
    *into_the_wall(["hand", "move"]),
    I("talk", M("\"Anybody down there?\" Just the river, very far off.")),
], visible=False, color=NAV, sprite=sp("grille_open", 440, 284, scale=0.5, filter="none"), walk_to=AT_GRILLE))

# the "thirty-one years" refrain is kept for the name and the win (the panel's round 11): elsewhere, other words
GOODBYE_PROMPT = "A lifetime on the other end of that pipe. I owe him more than a goodbye."
def goodbye_choices():
    """Gus's goodbye to Preacher (Grille's off): the two answers, offered again after Tank's thanks is passed on."""
    return [
        CH("\"Come with me.\"", [
            pause_before(M("\"Son, I'm too old to crawl and too wide for your hole. Somebody's got to work this handle.\""), 1.3, "cough_pipe"),
            M("\"...Go on. Tell the river I said hello.\"", sfx="flush")]),
        CH("\"Thank you, Preacher.\"", [
            SF("called_abel"),
            M("\"Abel. Name's Abel. Thirty-one years, and nobody's called me it.\""),
            pause_before(M("\"Go on.\""), 1.2),
            M("\"Tell the river I said hello.\"", sfx="flush")]),
    ]

PIPE_QUIET = 20   # seconds after Preacher's first pipe scene before Dunleavy's yard call may come (the panel's round 11)

def stand_up(choice):
    """A dialogue answer that ends the kneeling-at-the-bowl pose."""
    choice["then"] = [HIDE("gus_kneel_talk"), STOP_HIDING] + choice["then"]
    return choice

add(obj("toilet", "Toilet", "A stainless-steel toilet and sink in one unit.", 604, 370, 94, 202, [
    bend_spork("I lever it against the steel rim. The rim doesn't give. The spork does: folded flat, stiff as a screwdriver."),
    # the stash: behind the bowl, where the pipe goes into the wall (Kroll looks in toilets, not behind them)
    I("use_item", [M("I wedge the mirror into the gap behind the bowl, where the pipe goes into the wall. Kroll looks in toilets. Nobody looks behind them."),
                   REM("steel_mirror"), SF("mirror_stashed")], item="steel_mirror"),
    I("hand", [M("I fish the mirror out from behind the bowl. Damp, but it still throws the light."), ADD("steel_mirror"), SF("mirror_stashed", "false")], [F("mirror_stashed")]),
    *[I("use_item", M("Drop Shoes's radio in a toilet? He'd never forgive me. Neither would the radio."), item=x) for x in ("broken_radio", "cleaned_radio", "fixed_radio")],
    I("use_item", M("Not down the pipe. Preacher can mail it, but it goes to him on the line, under the door."), item="danny_letter"),
    I("look", M("A stainless-steel toilet and sink, all in one, so you can wash your hands where you... yes. The pipes behind it run right into the cell next door."), [ST("toilet", "full")]),
    I("look", M("The bowl's bailed dry. Down the pipe I can hear Preacher humming a hymn. It's a phone, if you've got nobody else to call."), [ST("toilet", "dry"), F("met_preacher")]),
    I("look", M("The bowl's bailed dry. Down the pipe, someone next door is humming a hymn. It's a phone, if you've got nobody else to call."), [ST("toilet", "dry")]),
    I("hand", [M("I flush. It roars like a jet engine and refills itself. Fine.", sfx="flush"), SS("toilet", "full")], [ST("toilet", "dry")]),
    I("hand", M("I flush. The whole tier hears it. Somewhere, someone flushes back. It's a language. I don't speak it yet.", sfx="flush")),
    I("talk", M("I say hello into the bowl. The water says \"blub\". The water is in the way."), [ST("toilet", "full")]),
    # on_the_pipe: the yard call (events, below) waits until 20 s after the scene's last line (the pose's end runs
    # after the last voice: advkit.voice.chain); the soft-lock search runs delays at once, so it is always false there
    I("talk", one_hero_pose("gus_kneel_talk", 7, [DELAY(PIPE_QUIET, [SF("on_the_pipe", "false")])]) + [
        SF("on_the_pipe"),
        M("I put my head down to the dry bowl. \"Hello? Anybody down there?\""),
        pause_before(M("\"Well, now. The new man found the phone. Abel Tate, son. They call me Preacher.\""), 1.4),
        M("\"That was my cell you're in, my first six years. Mind the grille. I did some work on it. There's old tunnels under us, son.\""),
        M("\"I need out, Preacher.\"", speaker="Gus"),
        pause_before(M("\"Then make a line, son: a good long thread and a weight. Drop it under your door. I'll tie something on.\""), 1.2),   # his take opens on a cough
        SF("met_preacher"), SCORE("met_preacher", 1)], [ST("toilet", "dry"), NF("met_preacher")]),
    # Gus kneels at the bowl for the whole conversation (the goodbye answer, added last, never had the stand-up)
    I("talk", [*hero_pose("gus_kneel_talk"), DLG("\"Go on, son.\"", list(map(stand_up, [
        CH("Grille's off, Preacher.", [
            pause_before(M("\"Then what are you still doing talking to a toilet, son?\""), 1.6, "cough_pipe"),
            SF("goodbye_said"),
            DLG(GOODBYE_PROMPT, [
                # Gus brings Tank up himself, so the choice needs only a visit to the chow hall (chow_left, already
                # in the proof's state), not a remembered kindness: a tank_fed bit doubled every segment after chow
                CH("Tank, in the chow hall. Big man. Says you looked after him.", [
                    SF("thanks_passed"),
                    M("\"That boy. Ate my cornbread for twelve months.\"", speaker="Preacher"),
                    pause_before(M("\"Tell him... no. He knows.\"", speaker="Preacher"), 1.4, "cough_pipe"),
                    DLG(GOODBYE_PROMPT, goodbye_choices())],
                   [NF("chow_left", "3"), NF("thanks_passed")]),
                *goodbye_choices()])], [ANY(ST("vent_grille", "cut"), ST("vent_grille", "open")), NF("goodbye_said")]),
        # two choices with the same words, one talk each (a talk's branch says one voiced line at most): the first
        # time he asks, the white king too
        CH("Cover me tonight. I'm cutting the grille.", [
            ADD("white_king"), SF("cover"), SCORE("cover", 1),
            M("\"Lord. All right. I'll flush every minute till my arm falls off. These pipes'll sing like Sunday.\""),
            M("\"And son. Take the white king off my old board. When you're out, hold it up for Birdie. He'll know the white side won.\""),
            M("\"Go on.\"", sfx="flush")],
           [INV("cell_night"), NF("cover"), SAWING, ANY(HAS("wrapped_blade"), HAS("hacksaw_blade")), NHAS("white_king")]),
        CH("Cover me tonight. I'm cutting the grille.", [
            SF("cover"), SCORE("cover", 1),
            M("\"Lord. All right. I'll flush every minute till my arm falls off. These pipes'll sing like Sunday.\""),
            M("\"Go on.\"", sfx="flush")],
           [INV("cell_night"), NF("cover"), SAWING, ANY(HAS("wrapped_blade"), HAS("hacksaw_blade")), HAS("white_king")]),
        # one choice per stage of the plan, each its own talk (Gus asks aloud, Preacher answers after him)
        *[CH("What's the plan?", lines, when) for when, lines in (
            ([NF("kite_received")], [M("\"A line, son. A long thread, a weight. Under your door. Then wait.\"")]),
            ([F("kite_received"), NF("kite_read")], [M("\"Read my kite against the Good Book. Chapter, verse, word. You got time.\"")]),
            ([F("kite_received"), F("kite_read"), NF("order_sent")], [M("\"Write what you need, son. Know what's in your way first, and what's under it. And a man can borrow a pencil, if he's friendly with the cart.\"")]),
            ([F("kite_received"), F("kite_read"), F("order_sent"), NF("reply_read")], [M("\"My answer's in numbers, same as before. Count careful.\""),
              M("\"No book named this time. A preacher starts at the beginning.\"", speaker="Preacher")]),
            # Dunleavy: what he's short of, then what pays it, then where to put it (PAY_WITH: what the game takes)
            ([F("kite_received"), F("kite_read"), F("order_sent"), F("reply_read"), NF("bribed"), NF("knows_debt"), NOT(PAY_WITH)], [M("\"Dunleavy looks away for a living, son. Find out what he's short of. Guards gossip in the showers like old women.\"")]),
            ([F("kite_received"), F("kite_read"), F("order_sent"), F("reply_read"), NF("bribed"), F("knows_debt"), NOT(PAY_WITH)],
             [M("\"Three hundred to Ruiz, and Friday coming. A scared man takes stamps or music. Find him one or the other.\"", speaker="Preacher")]),
            ([F("kite_received"), F("kite_read"), F("order_sent"), F("reply_read"), NF("bribed"), HAS("ruiz_marker")],
             [M("\"Ruiz's page, marked paid? Then Dunleavy's square and don't know it yet. Yard morning, it's his face at your door window, not Shoes's. Put it in his hand right there. A paid man smokes slow.\"", speaker="Preacher")]),
            ([F("kite_received"), F("kite_read"), F("order_sent"), F("reply_read"), NF("bribed"), NHAS("ruiz_marker"), PAY_WITH],
             [M("\"Shoes's stamps? A scared man takes a down payment. Yard morning, it's Dunleavy's face at your door window, not Shoes's. Put them in his hand right there. A paid man smokes slow.\"", speaker="Preacher")]),
            ([F("kite_received"), F("kite_read"), F("order_sent"), F("reply_read"), F("bribed"), NF("sock_got")],
             [M("\"Birdie's patient. That camera's lazy. And you're the clever one, son.\""),
              M("\"Next yard day: sun, that mirror, and wait till the eye on the pole looks at the wall.\"", speaker="Preacher")]),
            ([F("kite_received"), F("kite_read"), F("order_sent"), F("reply_read"), F("bribed"), F("sock_got")], [
                M("\"You got the sock? Then it's a matter of nerve, son. And me, flushing like a fool. And when you're down there: left. Always left.\""),
                M("\"I stoked that boiler house as a trusty, years back. They never shut the right side off. Too cheap, and too scared.\"")]))],
        CH("Tell me about this cell.", [M("\"Built 1911, for the madhouse. Steam tunnels under everything, boiler house to the river. Bricked up the doors in '58 and forgot.\""),
            M("\"My fourth year in here I got the mortar soft round that grille with a spoon and a lot of spit. Then they moved me next door. Somebody ought to use my hole, son.\""),
            SF("tunnels_known")]),
        CH("What are you in for?", [M("\"A man hurt my sister, son. I was quicker than the law. Thirty-one years, and I'd still be quicker.\""),
            M("\"The Hole? They keep me here 'cause I keep walking out of everywhere else. On paper.\""),
            # he asks back, and Gus tells him (the opening's own recorded words), so Danny's letter pays off something said aloud
            M("\"And you, son? They don't put a man in the Hole for parking tickets.\"", speaker="Preacher"),
            M(INTRO_DANNY),
            M("\"Family. Lord. Same sentence, son. Just a different judge.\"", speaker="Preacher")]),
        CH("Who's Birdie?", [M("\"My sister's boy. Six when they put me in. Flies his little machine like it's a kite now. Patient boy.\"")], [F("order_sent")]),
        CH("Why help me?", [M("\"I'm too old to crawl and too stubborn to die in here without winning something.\""),
            M("\"Birdie's flying machines over prison walls for his old uncle. Least I can do is give him somebody worth flying for.\"")]),
        CH("That's all for now.", [M("\"Go with God, and go quiet.\"")]),
    ])))], [ST("toilet", "dry")]),
    I("use_item", one_hero_pose("gus_kneel_bail", 3.2) + [M("I bail the bowl with the cup, scoop by scoop, into the sink. Gross. Effective. Without the water in the way, the pipe carries every sound from next door: someone humming a hymn, and a slow cough."), SS("toilet", "dry"), SCORE("bail", 1)],
      [ST("toilet", "full")], item="styrofoam_cup"),
    I("use_item", M("It's already dry."), item="styrofoam_cup"),
    I("use_item", M("I am not flushing my only roll of toilet paper. It has a destiny."), item="toilet_paper"),
    I("use_item", M("Down the pipe? Preacher said the line, and he'd know."), item="order_kite"),
    I("use_item", M("\"That's my own hand. You've got the Good Book. Count.\"", speaker="Preacher"), [ST("toilet", "dry"), F("met_preacher")], item="kite"),
    I("use_item", M("\"Where does any book start, Mulvaney? Count from there.\"", speaker="Preacher"), [ST("toilet", "dry"), F("met_preacher")], item="reply_kite"),
    I("use_item", M("\"Not yet. Hold it up when you're out.\"", speaker="Preacher"), [ST("toilet", "dry"), F("met_preacher")], item="white_king"),
], state="full", walk_to=(590, 612, "right")))

add(obj("sink", "Sink", "The little steel sink on top of the toilet unit.", 604, 326, 74, 44, [
    I("use_item", M("The sink runs three seconds at a time. It's the bowl where the water's in the way."), item="styrofoam_cup"),
    bend_spork("I lean it on the sink's edge till it creases double. A flat little blade. Prison toolmaking, lesson one."),
    I("look", M("A push-button tap that runs for exactly three seconds, cold.")),
    I("hand", M("I splash my face. Three seconds of cold water. Today's highlight.")),
    I("talk", M("I gargle a hymn. Preacher gargles back."), [F("met_preacher")]),
    I("talk", M("I gargle a hymn. Somewhere next door, someone gargles back.")),
    I("use_item", [M("I soak the roll under the tap till it's a gray sludge that holds its shape. Papier-mâché, Hole edition."), REM("toilet_paper"), ADD("wet_paper")], item="toilet_paper"),
    I("use_item", M("Wetting it again won't help. It needs something to bind it."), item="wet_paper"),
], color="rgba(160,200,220,0.35)"))

add(obj("cell_mirror", "Steel Mirror", "A polished-steel mirror bolted over the sink.", 611, 188, 62, 114, [
    I("look", M("Polished steel, not glass: glass is a weapon. My face looks back, blurry and tired. Somebody's going to have to look this tired in my bunk.")),
    I("hand", M("Bolted flush to the wall, no screw heads. This one's going nowhere. Maybe somebody else's isn't.")),
    I("talk", M("\"You can do this.\" The mirror is unconvinced.")),
    I("use_item", M("No screws to turn. Whoever hung this one did it properly."), item="bent_spork"),
]))

add(obj("ceiling_light", "Caged Light", "A bulb in a steel cage.", 444, 9, 76, 61, [
    I("look", M("A bulb in a cage. Live wires run in behind it. Live wires and wet hands: pass.")),
    I("hand", M("Hot. And caged. And wired to a building that would love to electrocute me.")),
    I("talk", M("\"Could you be a little less fluorescent?\" It could not.")),
    wet_fingers_warning("bent_spork"),
    I("use_item", DIE("Lights Out, Permanently", "You poked a bent spork into a live light fitting with wet hands. The whole tier went dark, and so did you. Leave the wiring alone."), item="bent_spork"),
    wet_fingers_warning("spork"),
    I("use_item", DIE("Lights Out, Permanently", "You poked a spork into a live light fitting with wet hands. The whole tier went dark, and so did you. Leave the wiring alone."), item="spork"),
]))

add(obj("left_wall", "Left Wall", "The wall I share with D-13.", 0, 60, 235, 180, [
    I("look", M("The wall I share with D-13. Somebody on the other side coughs at night, like a man with all the time in the world.")),
    I("hand", [M("I knock twice. Two knocks come back. Preacher's still there. So am I.", sfx="pipe_knock"), SF("knocked")], [F("met_preacher")]),
    I("hand", [SOUND("pipe_knock"), DELAY(1.4, [SOUND("pipe_knock")]), DELAY(2.6, [M("\"Use the phone, son. Bail your bowl.\"", speaker="Preacher")]), SF("knocked")]),
    I("talk", [M("\"Hello?\"", speaker="Gus"), M("\"...bowl...\"", speaker="Preacher")]),
], color=NAV))

# Hints: the last match wins, so they run from the least to the most urgent.
CELL_OBJS = ["gus_slot", "gus_crouch", "gus_crawl", "dunleavy_face", "kroll_face", "kroll_day_face", "gus_kneel_bail", "gus_kneel_talk", "gus_saw",
             "gus_lie_back", "gus_lie_side", "gus_sit_edge", *BED_POSES, "wall_shelf", "cell_door", "door_window", "food_slot", "door_gap",
             "bunk", "blanket", "bunk_sheet", "slit_window", "bible", "chess_set", "request_form", "toilet_paper_roll",
             "toothpaste_tube", "vent_grille", "toilet", "sink", "cell_mirror", "ceiling_light", "left_wall"]
SHELF_ART = ["request_form_art", "toilet_paper_roll_art", "toothpaste_tube_art"]
# the sun through the slit, on the floor: by the toilet in the morning, over by the bunk in the evening (build_sunbar.py)
add(obj("sunbar", "Stripe of Sun", "Sun from the slit window, lying on the floor.", 510, 714, 420, 136, [], layer="floor",
        sprite=sp("sunbar", 210, 68, cols=2, pass_through=True, filter="none", frame_when=[{"when": [EVENING], "frame": 1}])))
V["cell"] = view("cell", "Cell D-14", None, START,
    ["sunbar", "cell_dust", "cell_moth"] + CELL_OBJS[:16] + ["door_waiting", "tray_slot", "tray", "shoes_body", "kroll_body", "dunleavy_body", "dunleavy_waiting_body", "shoes_face", "dunleavy_waiting"] + CELL_OBJS[16:] + SHELF_ART, bg="cell_day", hints=[
    H("Everything in this cell is something else waiting to happen. Look at everything, then try your hands on it."),
    H("Mornings, the cell door opens: knock on it, and you go out to the yard or the showers, depending on the day. To come back, knock on the gate or the bars, or talk to the guard.", [MORNING, NOT_OUT],
      "Somebody always comes by this door in the mornings. Maybe it opens for you, too."),
    H("Nothing more today. Lie on the bunk to pass the night.", [EVENING], nudge="Days end. You decide when."),
    # the generic time-of-day hints sit early, so every specific hint after them wins (hints are last-match)
    H("Nothing more today. Lie on the bunk to pass the night.", [EVENING, F("order_sent")], nudge="Days end. You decide when."),
    H("Mornings, use the door. It's the yard or the showers, depending on the day.", [MORNING, NOT_OUT, F("order_sent")], nudge="Some things only happen outside this cell."),
    H("Breakfast came with more than breakfast. Take the tray.", [MORNING, NHAS("styrofoam_cup"), NF("tray_kept")], nudge="Nothing that comes through the slot is only what it looks like."),
    H("Somebody's coughing through the left wall. Knock.", [NF("knocked"), ST("toilet", "full"), NF("met_preacher")],
      "Somebody's on the other side of that left wall. People who cough can hear knocks."),
    H("The toilet's plumbing runs into his cell: empty the bowl with something that holds water, then talk into it.", [F("knocked"), ST("toilet", "full"), NF("met_preacher")],
      "He told you how to reach him. What's between your bowl and his?"),
    H("The bowl's dry. Talk into it.", [ST("toilet", "dry"), NF("met_preacher")], nudge="Empty bowl, open pipe. Who's on the other end?"),
    H("Preacher wants a line. Make it from a long thread off the blanket and and a heavy little weight from the shelf. Click one item, then the other.", [F("met_preacher"), NHAS("fishing_line"), NHAS("hook_line")],
      "Preacher asked for something long and something heavy. You're sitting on one of them."),
    H("Use the fishing line on the gap under the door.", [F("met_preacher"), NF("kite_received"), ANY(HAS("fishing_line"), HAS("hook_line"))],
      "A line that travels. A door with a gap. Preacher's on the other side of it."),
    H("The kite's a book code. Each group is chapter, verse and word. Use it on the Bible, and count the words carefully.", [HAS("kite"), NF("kite_read")],
      "Numbers in threes. There's exactly one book in this cell."),
    H("You need a pencil. Shoes comes by with breakfast; talk to him through the window.", [F("kite_read"), NHAS("pencil_stub")],
      "To write back, you need something to write with. Who comes to your door every morning?"),
    H("Use the pencil on the request form on the shelf to write your order, then send it down the line under the door.", [F("kite_read"), HAS("pencil_stub"), NF("order_sent")],
      "Paper's on the shelf. Your answer goes the way his kite came."),
    H("Preacher's answer is numbers too, but it names no book. Use it on the Bible. A preacher starts at the beginning, so Genesis.", [HAS("reply_kite"), NF("reply_read"), NF("reply_book")],
      "Chapter one, verse three. Every book has one. Where would a preacher start?"),
    H("Use Preacher's answer on the Bible again: Genesis 1:3, the seventh word.", [HAS("reply_kite"), NF("reply_read"), F("reply_book")],
      "You've found the verse. Read it, and count."),
    H("Something shiny to flash. The shower mirror hangs on its last screw, and the spork folds on any hard edge.", [F("reply_read"), NF("mirror_taken")],
      "Birdie answers light with light. What in this prison throws light? Shower days, look at the walls."),
    H("The request form can ask for more than paper dreams. The step-down program gets you evening chow with other people. Use the pencil on it.", [HAS("pencil_stub"), F("chow_privilege", "false"), F("order_sent")],
      "That request form has a front as well as a back."),
    H("Look at Shoes's radio in your items. Corroded contacts want something gritty, a missing tab wants something thin and metal.", [ANY(HAS("broken_radio"), HAS("cleaned_radio")), F("order_sent")],
      "You were a mechanic. Look at the radio closely. Two things are wrong with it."),
    H("Dunleavy needs paying, and you're broke. Shoes's radio died. Ask him about it at breakfast, then fix it.", [F("knows_debt"), NF("bribed"), NHAS("stamp_book"), NHAS("ruiz_marker"), NHAS("fixed_radio"), NHAS("broken_radio"), NHAS("cleaned_radio")],
      "Dunleavy needs money and you have none. Who on this tier would pay for a favor?"),
    H("Shoes only comes round in the morning. Give him the radio then. Or find someone in the chow hall who wants music.", [HAS("fixed_radio"), F("order_sent")],
      "A working radio is worth something to its owner. Maybe to someone else, too."),
    H("Step-down is approved, so in the evening, after your hour out, use the door. Chow hall, three times only.", [EVENING, F("chow_privilege"), NF("chow_left", "0"), NF("ate_chow")], nudge="That slip in the morning was good news. Evenings, the door."),
    H("Dunleavy runs the yard. On a yard-day morning his face is at your door window instead of Shoes's: give him the stamps or Ruiz's marker then, once you know what he owes.", [ANY(HAS("stamp_book"), HAS("ruiz_marker")), F("order_sent"), NF("bribed")],
      "You've got something a tired guard might want. Mornings, the guards come to your door."),
    H("Next yard day, flash the mirror at the pines while the camera looks at the wall, then hook the sock off the roof.", [F("bribed"), NF("sock_got")],
      "Dunleavy's paid. Next yard day, Birdie's waiting for a signal. Mind the camera."),
    H("Soak the toilet paper at the sink, knead in the soap, press on the hair. A head for your bunk.", [F("sock_got"), NHAS("dummy_head"), NF("dummy_made")],
      "Kroll's light only has to see a head on your pillow. What's pale and shapeable, and what's hair-colored?"),
    H("Wrap a blade in a strip of sheet. Tonight: the dummy in the bunk, Preacher flushing, then cut.", [ANY(HAS("hacksaw_blade"), HAS("wrapped_blade"))],
      "A blade with no handle opens your hand before it opens a bolt. Tonight you'll need a grip, a stand-in for the count, and a lot of noise."),
    # earning the order: what's in the way, and what's under it
    H("Before you write the order, look closely at the floor grille. What would get you through it?", [F("kite_read"), HAS("pencil_stub"), NF("order_sent"), NF("grille_known")],
      "You can't ask for what you need until you know what's in the way."),
    H("Ask Preacher about this cell (talk into the dry toilet): what's under the floor?", [F("kite_read"), F("grille_known"), NF("tunnels_known"), NF("order_sent")],
      "Blades for the bolts, sure. And after the bolts? Preacher knows this building."),
    # the shakedown
    H("The mirror's behind the toilet. Hand the toilet to fish it out.", [F("mirror_stashed"), F("shakedown_done")], nudge="You hid something. Where?"),
    H("It's the last night, and you can finally write to Danny. Pencil on the form, then send it to Preacher on the line.", [F("sock_got"), NF("letter_sent")], nudge="One thing you've never managed to write. Tonight you can."),
    H("Step-down is approved, so in the evening, after your hour out, use the door. Chow hall, three times only.", [EVENING, F("order_sent"), F("chow_privilege"), NF("chow_left", "0"), NF("ate_chow")], nudge="That slip in the morning was good news. Evenings, the door."),
    H("Shakedown tomorrow. Stash the mirror before you sleep, somewhere Kroll won't look. Behind the toilet, say.", [F("mirror_taken"), NF("shakedown_done"), HAS("steel_mirror")],
      "Kroll's tossing cells for a mirror. Where does nobody ever look?"),
    # the escape night: the chow hall can wait (these come after the step-down hint so they win the evening)
    H("Soak the toilet paper at the sink, knead in the soap, press on the hair. A head for your bunk; then lie down and let the lights go out.",
      [EVENING, F("sock_got"), NHAS("dummy_head"), NF("dummy_made")],
      "The chow hall can wait. Tonight Kroll's light only has to see a head on your pillow."),
    H("Everything's ready. Skip the chow hall tonight. Lie on the bunk and let the lights go out.",
      [EVENING, F("sock_got"), ANY(HAS("dummy_head"), F("dummy_made"))],
      "No more errands. Whatever happens next happens after lights-out."),
    H("That's Dunleavy's face at the door window, not Shoes. Use the stamps or Ruiz's marker on him (or the window, or the slot) before you go out.",
      PAY_DUE, "Look who's at the door window this morning. You've got something he wants."),
    H("Shower day. The loose mirror's in there; bring the folded spork.", [MORNING, SHOWER_DAY, NOT_OUT, F("reply_read"), NF("mirror_taken")], nudge="It's a shower day, and there's something on that wall you want."),
    H("Yard day, and Dunleavy's paid. Go out to the yard and flash the mirror at the pines while the camera looks away.", [MORNING, YARD_DAY, NOT_OUT, F("bribed"), NF("sock_got")], nudge="Dunleavy's paid, and it's a yard day. Birdie's waiting."),
    H("Yard day, and Dunleavy's paid. Fish the mirror out from behind the toilet first, then out to the yard.", [MORNING, YARD_DAY, NOT_OUT, F("bribed"), NF("sock_got"), F("mirror_stashed")],
      "Your signal lamp's still hidden."),
])
V["cell_night"] = view("cell_night", "Cell D-14, Night", None, START,
    ["door_gap_light", "cell_dust"] + CELL_OBJS + SHELF_ART + ["dummy_in_bunk", "grille_hole", "torch_spot"], hints=[
    H("Night. Kroll walks the tier. When you hear his keys, be in your bunk, or leave someone there.", nudge="Night. The toilet's your phone, and the bunk sleeps you to morning."),
    H("Tuck the dummy head into the bunk.", [HAS("dummy_head")], "Your stand-in belongs where Kroll's light will look."),
    H("Before cutting, ask Preacher through the toilet to cover the noise.", [HAS("wrapped_blade"), NF("cover"), SAWING],
      "A saw on steel at night rings like a bell. Who could make a louder noise?"),
    H("Wrap a blade in a strip of sheet first. Bare, it bites.", [HAS("hacksaw_blade")], nudge="Hold a hacksaw blade bare and it saws your palm before the bolt."),
    H("Preacher's flushing. Use the wrapped blade on the grille.", [F("cover"), ST("vent_grille", "bolted")], nudge="The pipes are roaring. Saw while they do."),
    H("Two bolts to go. Wait out Kroll's round (the dummy in the bunk, or you in it), then saw again.", [F("cover"), ST("vent_grille", "half")], nudge="Halfway. The count comes round; then finish it."),
    H("Shakedown at breakfast: stash the mirror behind the toilet before you sleep.", [F("mirror_taken"), NF("shakedown_done"), HAS("steel_mirror")], nudge="The tier said shakedown. Where won't Kroll look?"),
    H("Lift the grille out and crawl in. Make sure someone's asleep in your bunk first.", [ANY(ST("vent_grille", "cut"), ST("vent_grille", "open"))],
      "The grille's free. The count still checks your bunk."),
    # last, so it wins while Kroll's round is coming (the fair-hunt rule)
    H("Kroll's coming. Into the bunk, or leave somebody in it.", [KROLL_NEAR], "Footsteps and keys: the count."),
])

# ── THE YARD ─────────────────────────────────────────────────────────────
add(obj("yard_gate", "Cage Gate", "The cage's gate, and Dunleavy outside it.", 35, 155, 132, 515, [
    I("look", M("The gate. Dunleavy's outside it, leaning on the fence, smoking slow. He's not looking at me. That's the point."), [F("bribed")]),
    I("look", M("The gate, and Dunleavy beyond it, smoking, with one eye on me the way you'd watch a dog you've been told bites.")),
    # every guarded way out works the same: knock (Hand), ask the guard (Talk) or walk up (Move), and the guard asks
    *same_as(I("hand", DLG("\"Done, Mulvaney?\"", [
        CH("Done. Take me back in.", [IF([F("sock_got")], [M("At the gate Dunleavy pats me down like he's dusting a shelf. He doesn't look at my socks. He doesn't look at anything.", sfx="door_slam")],
                                         [M("Dunleavy pats me down and walks me back to the Hole.", sfx="door_slam")]),
                                      *TO_EVENING, ARRIVE("cell", AT_DOOR, **DOOR)]),
        CH("Not yet.", [M("\"Clock's running.\"", speaker="Dunleavy")]),
    ])), "talk", "move"),
    *[I("use_item", M("Not out here, with the camera on us. Mornings, through the slot."), item=x) for x in ("stamp_book", "ruiz_marker")],
    *copy.deepcopy(SAW_THE_CAGE),
], color=NAV, label="Gate (back)"))

# the near misses with the signal (the panel's round 11): what else is shiny, or bright, in his pockets out here
FOIL_IN_THE_SUN = "A crumpled square of butter foil. It winks at the sun and the sun ignores it. I need something flat and polished."
add(obj("yard_camera", "Camera", "A security camera on a pole.", 555, 117, 69, 342, [
    I("look", M("Right now it's pointed straight at me. Whatever I do next, I don't do it now."), [WATCHING]),
    I("look", [M("A camera on a pole. It swings toward me, holds, then swings away to the wall, then back, all day long. I'd hate to be on the wrong end of it when I'm doing something interesting."), SF("camera_seen")], [NF("camera_seen")]),
    I("look", M("Toward me, hold, away to the wall. All day.")),
    I("hand", M("It's outside the cage and up a pole. Which is the whole idea.")),
    I("talk", M("\"Morning, camera.\" It whirs. That's either hello or a report.", sfx="camera_servo")),
    I("use_item", M("Flash the camera? That's how you lose a yard. The pines are where the mirror talks."), item="steel_mirror"),
    I("use_item", M(FOIL_IN_THE_SUN), item="butter_foil"),
], color="rgba(220,90,90,0.40)"))

add(obj("treeline", "Treeline", "Pines and marsh beyond the wall.", 202, 183, 586, 126, [
    I("use_item", M(FOIL_IN_THE_SUN), item="butter_foil"),
    I("use_item", M("A penlight against the sun? Birdie answers daylight. I need a mirror."), item="penlight"),
    I("look", M("Past the wall and the razor wire: a dark line of pines and the flat marsh. Somewhere in there, if Preacher's right, Birdie is waiting."), [F("order_sent")]),
    I("look", M("Past the wall and the razor wire: a dark line of pines and the flat marsh. Freedom, a quarter mile off, with a wall in the way.")),
    I("hand", M("It's a quarter mile away and there's a wall in between. I can wave.")),
    I("talk", M("I whistle. A heron takes off. That's not who I meant.")),
    I("use_item", M("Not with Dunleavy watching me like a dog he's been told bites. He's got to be looking somewhere else."), [NF("bribed")], item="steel_mirror"),
    I("use_item", M("Flash at who? Out past the wire, they don't know to look. Not yet. I need to get word out first."), [NF("order_sent")], item="steel_mirror"),
    I("use_item", M("Preacher's answer is still a strip of numbers in my pocket. Read it first, then start flashing things at trees."), [NF("reply_read")], item="steel_mirror"),
    I("use_item", M("Birdie's done his part. No sense lighting up the yard twice."), [F("sock_got")], item="steel_mirror"),
    I("use_item", M("I've signaled. Now the sock's up there on the roof, waiting."), [F("drone_dropped")], item="steel_mirror"),
    I("use_item", M("Something flashed back from the pines. Now I wait."), [F("signal_sent"), NF("drone_dropped")], item="steel_mirror"),
    # one warning, then the death: never flash with the camera watching
    I("use_item", [M("I raise the mirror, and the camera's lens swings round onto me. I drop my hand and scratch my ear like a man with nothing to hide. Wait for it to look at the wall."), SF("cam_warned"),
                    zoom_on((606, 175), 1.6, 0.8), DELAY(2.5, [zoom_on((480, 360), 1, 1.2)])],
      [WATCHING, NF("cam_warned")], item="steel_mirror"),
    I("use_item", DIE("Lights, Camera, Lockdown", "You flashed a signal mirror straight down the lens of a security camera. Somewhere a monitor lit up like the Fourth of July. The yard closed, and so did the plan. Watch the camera: it looks at you, then it looks away."), [WATCHING], item="steel_mirror"),
    # the signal: the drone flies in from the trees, drops the sock on the roof and leaves
    I("use_item", one_hero_pose("gus_mirror", 3) + [
        M("The camera's facing the wall. I catch the sun in the mirror and flick it at the pines. Once. Twice. Three times. Nothing. Then, from the trees: a tiny flash, back."),
        zoom_on((520, 245), 1.7, 1.4),
        SF("signal_sent"), SCORE("signal", 3),
        DELAY(2, [M("A buzz like an angry wasp. A black drone skims the razor wire, hangs over the cage, and lets go of something. Thump: a knotted gray sock lands on the mesh roof.", sfx="drone_buzz"),
                  SHOW("drone_flyin"), SF("drone_dropped"), zoom_on((480, 160), 1.45, 1.2)]),
        DELAY(6.2, [HIDE("drone_flyin"), SHOW("sock_on_roof")]),
        DELAY(7.4, [zoom_on((480, 360), 1, 1.4)])], item="steel_mirror"),
], walk_to=AT_PINES))

def hook_the_sock():
    """The line runs from his raised hand up to the sock's knot while he works it (the thread baked into gus_hook.png
    stops short of the roof; the panel's round 16), and the sock goes when the pose ends, as it drops into his hands."""
    return [SHOW("hook_thread")] + one_hero_pose("gus_hook", 3, after=[HIDE("hook_thread"), HIDE("sock_on_roof")]) + [
        M("I thread the hook up through the mesh, snag the knot, and work it to the edge. The sock flops through a gap into my hands: two hacksaw blades, a penlight and a folded map, hand-drawn. I stuff it all down my jumpsuit leg."),
        ADD("hacksaw_blade"), ADD("penlight"), ADD("tunnel_map"), SF("sock_got"), SCORE("sock", 3)]

# the fishing line from his hand to the knot: gus_hook.png's thread tip is game px (42, 2) of a 60 x 138 frame drawn
# at scale 2 from (465, 600), so screen (489, 237); the knot sits at the sock's top. One game pixel wide, the thread's
# own dark, no sag (it is pulled taut). Its second frame's hand is lower on the same line.
_THREAD = obj("hook_thread", "Fishing Line", "My line, up through the mesh.", 486, 60, 6, 180, [], visible=False, color=PERSON)
_THREAD["line"] = {"from": [489, 237], "to": [488, 66], "sag": 0, "width": 2, "color": [40, 34, 40], "outline": None}
add(_THREAD)

add(obj("cage_roof", "Mesh Roof", "Chain-link across the top of the cage.", 0, 0, 960, 85, [
    I("look", M("Chain-link across the top of the cage, so nobody climbs out. Or so nothing drops in. Thanks, architects."), [NF("drone_dropped")]),
    I("look", M("Chain-link and pigeons. Birdie's delivery is down my jumpsuit leg."), [F("sock_got")]),
    I("look", M("A gray sock lies on the mesh, knotted at the top and bulging. Just out of reach.")),
    I("hand", M("I jump. I miss. I'm forty.")),
    I("talk", M("\"Down here.\" The roof does not oblige.")),
    I("use_item", hook_the_sock(), [F("drone_dropped"), NF("sock_got")], item="hook_line"),
    I("use_item", M("The line goes up through the mesh fine, but it just slides off the sock. It needs a hook."), [F("drone_dropped"), NF("sock_got")], item="fishing_line"),
    I("use_item", M("I can't reach it with a spork. If I tied it to a line, though..."), [F("drone_dropped"), NF("sock_got")], item="bent_spork"),
    *[I("use_item", M("Nothing up there but sky and pigeons."), item=x) for x in ("hook_line", "fishing_line")],
    I("use_item", M("I angle it up through the mesh. Sky, pigeon, sky. It's the trees that need talking to."), item="steel_mirror"),
    *copy.deepcopy(SAW_THE_CAGE),
], color="rgba(200,200,200,0.25)", walk_to=UNDER_ROOF))

add(obj("sock_on_roof", "Sock", "A knotted gray sock on the mesh roof.", 465, 77.3, 55, 70, [
    I("look", M("A gray tube sock, knotted and bulging, lying on the mesh. Birdie's delivery.")),
    I("hand", M("I jump. I miss. Forty-year-old knees file a complaint.")),
    I("talk", M("\"Come to Papa.\" It does not.")),
    I("use_item", hook_the_sock(), [NF("sock_got")], item="hook_line"),
    I("use_item", M("The line goes up through the mesh fine, but it just slides off the sock. It needs a hook."), item="fishing_line"),
    I("use_item", M("I can't reach it with a spork. If I tied it to a line, though..."), item="bent_spork"),
], visible=False, color=ITEMC, walk_to=UNDER_ROOF, sprite=sp("sock_on_roof", 29, 27)))

# far over the treeline, right to left, dipping behind the pines (bottom centre, 960x720); the marsh ending's drone sheet
DRONE_GLIMPSE = [(560, 196), (330, 206), (240, 226)]
add(obj("yard_drone", "Drone", "Something small and black, far over the pines.", 790, 200, 84, 35, [], visible=False, color=PERSON,
        sprite=sp("marsh_drone", 42, 13, 2, 8, pass_through=True)))

def yard_preacher_dlg(prompt):
    return DLG(prompt, speaker="Preacher", choices=[
        CH("Tell me about the camera.", [M("\"That camera's got a lazy eye, son. Spend a minute watching it, you'll see.\"")]),
        CH("Where's Birdie?", [M("\"In there. Patient boy. Gets it from his uncle.\"")], [F("order_sent")]),
        CH("How do I get Dunleavy to look away?", [M("\"Every guard in this place wants something, son. Dunleavy wants it worse. And guards talk like we're furniture.\"")], [F("kite_read"), NF("bribed")]),
        CH("Nice day.", [M("\"Every day's a nice day you're still breathing, son.\"", speaker="Preacher")]),
    ])
add(obj("preacher_yard", "Preacher", "An old man in the next cage.", 881, 586.7, 150, 400, [
    I("look", M("Preacher, in the next cage: thin, white-bearded, wire glasses, fingers hooked in the chain-link. He looks like a church that's been through a war."), [F("met_preacher")]),
    I("look", M("An old man in the next cage: thin, white-bearded, wire glasses, fingers hooked in the chain-link. He looks like a church that's been through a war.")),
    I("hand", M("I put my hand to the fence. He puts his to the other side. Neither of us says anything about it.", sfx="fence_rattle")),
    I("talk", M("\"New man in D-14? Bail your bowl, son. Pipes carry. We'll talk proper.\"", speaker="Preacher"), [NF("met_preacher")]),
    I("talk", [SF("yard_met"), yard_preacher_dlg("\"So that's the face that goes with the voice.\"")], [NF("yard_met")]),
    I("talk", yard_preacher_dlg("\"Son.\"")),
    I("use_item", M("\"Not at me, son. At the trees. And not while that thing's looking.\"", speaker="Preacher"), item="steel_mirror"),
    I("use_item", M("\"That's my own hand. You've got the Good Book. Count.\"", speaker="Preacher"), [F("met_preacher")], item="kite"),
    I("use_item", M("\"Where does any book start, Mulvaney? Count from there.\"", speaker="Preacher"), [F("met_preacher")], item="reply_kite"),
    I("use_item", M("\"Not yet. Hold it up when you're out.\"", speaker="Preacher"), [F("met_preacher")], item="white_king"),
    I("use_item", M("\"Pretty. That's Shoes's, ain't it?\"", speaker="Preacher"), [F("met_preacher")], item="fixed_radio"),
    # the drop's contents: he ordered them, so he answers them (round 17)
    *[I("use_item", M("\"Not in front of that camera. Down your leg, and keep it there.\"", speaker="Preacher"), item=x) for x in ("hacksaw_blade", "penlight", "wrapped_blade")],
    I("use_item", M("\"Birdie drew that from the county records. Left. Always left.\"", speaker="Preacher"), item="tunnel_map"),
    I("use_item", M("\"Those are for a scared man. I'm past scared.\"", speaker="Preacher"), item="stamp_book"),
], color=PERSON, sprite=sp("preacher", 41, 108, 13, 1.5)))

add(obj("yard_drain", "Drain Grate", "A small iron drain in the cage floor.", 440, 606, 87, 52, [
    I("look", M("A drain. Four-inch holes. Don't think it. I'm not that thin, and neither is anyone.")),
    I("hand", M("Welded shut. And full of cigarette butts.")),
    I("talk", M("\"Anybody down there?\" A rat's echo says no.")),
]))

add(obj("dandelion", "Dandelion", "A dandelion in a crack.", 255, 480, 62, 85, [
    I("look", M("A dandelion, growing out of a crack in the concrete. Doing time like the rest of us, and blooming anyway.")),
    I("hand", M("I leave it be. It's the only other thing up here that grew where it wasn't supposed to.")),
    I("talk", M("\"Keep going, kid.\"", speaker="Gus")),
], color="rgba(240,220,60,0.45)"))

add(obj("basketball", "Basketball", "A deflated basketball.", 760, 500, 58, 76, [
    I("look", M("A basketball, flat as a pancake. There's no hoop. There's never been a hoop. Somebody's idea of a joke, or of rehabilitation.")),
    I("hand", M("I dribble it. It goes \"fwump\" and stays on the floor.")),
    I("talk", M("\"Nice dribble,\" I tell it. It does not dribble.")),
], color="rgba(220,120,60,0.40)"))

V["yard"] = view("yard", "Yard Cage", None, AT_PINES[:2],
    ["dunleavy_smoke", "camera_head", "cage_roof", "yard_gate", "treeline", "yard_camera", "preacher_yard", "yard_drain",
     "dandelion", "basketball", "sock_on_roof", "hook_thread", "gus_mirror", "gus_hook", "drone_flyin", "yard_drone"],
    on_enter=[IF([F("bribed"), F("order_sent"), NF("sock_got")], [SOUND("padlock_snap"), DELAY(0.6, [SOUND("lighter")]), DELAY(1.6, [M("\"Twenty minutes. I smoke slow.\"", speaker="Dunleavy")])],
                 [M("Dunleavy locks the gate behind me and leans on the fence outside, watching.")]),
              # the first visit, about 20 s in: Birdie's drone crosses far over the treeline (foreshadowing the drop)
              # (a plain delay, not a chained one: it only ever shows and moves the drone, and only if he's still out here;
              # the flag is read nowhere else, so the proof folds it: a first-time line)
              IF([NF("drone_glimpsed")], [SF("drone_glimpsed"), DELAY(20, [IF([INV("yard")], [
                  SHOW("yard_drone"), MOVE_OBJ("yard_drone", DRONE_GLIMPSE, 6.5, facing="left", hide_at_end=True, fade_out=0.8),
                  M("A buzz past the wire, like a wasp the size of a dinner plate. Gone behind the pines before the tower turns.", sfx="drone_buzz"),
                  M("\"Hear that? Patient boy.\"", speaker="Preacher")])])])],
    hints=[
    H("Fresh air. Preacher's in the next cage; talk to him. And watch that camera."),
    H("No one outside knows to look for you yet. Get word to Preacher first.", [NF("order_sent")], nudge="Your signal has no one to see it yet."),
    H("Dunleavy has to look away. In the showers you'll learn what he needs.", [F("order_sent"), NF("bribed"), NF("knows_debt")], "Dunleavy's money trouble is no secret in the showers. The tiles carry every word."),
    H("Dunleavy owes three hundred. On a yard-day morning he comes to your door window himself: pay him with Shoes's stamps, or Ruiz's marker.", [F("order_sent"), NF("bribed"), F("knows_debt")], nudge="You know his price. Mornings, he's at your door."),
    H("You need a mirror for the signal. There's a loose one in the showers.", [F("bribed"), NHAS("steel_mirror"), NF("drone_dropped"), NF("mirror_taken")], nudge="The pines are waiting for a flash. You need something shiny."),
    H("Your mirror's behind the toilet in your cell. Bring it next yard day.", [F("bribed"), NHAS("steel_mirror"), NF("drone_dropped"), F("mirror_stashed")], nudge="Your signal lamp is back in the cell, hidden."),
    H("Preacher's reply is still in numbers. Read it at the Bible first.", [F("order_sent"), NF("reply_read")], nudge="That strip of numbers is still unread."),
    H("Watch the camera. When it turns to the wall (listen for its motor), use the mirror on the treeline.", [F("bribed"), HAS("steel_mirror"), NF("drone_dropped")],
      "A man with a mirror only flashes while somebody's looking the other way. Including machines."),
    H("The sock's on the roof. Tie the bent spork to the fishing line for a hook, then use it on the sock.", [F("drone_dropped"), NF("sock_got")],
      "It's out of reach. Your line goes under doors; could it go up through mesh, with something to grab?"),
])

# ── THE SHOWERS ──────────────────────────────────────────────────────────
def overhear(first):
    """The guards' talk about Dunleavy's debt, heard through the bars (once)."""
    top = {"position": "top"}   # the talk box stays off the drain and the stall floor (round 16)
    return [M(first, **top),
            M("\"...three hundred, Dunleavy? To RUIZ? You know what Ruiz does to people who are late?\"", speaker="Kroll", **top),
            DELAY(0.1, [M("\"Friday. I'll have it Friday. I'll have it somehow.\"", speaker="Dunleavy", **top)]),
            M("Three hundred dollars by Friday. A tired man who needs money is a man who might look the other way.", **top),
            SF("knows_debt"), SCORE("debt", 2)]

add(obj("shower_bars", "Bars", "The stall's barred door, and the guards outside.", 788, 20, 172, 680, [
    I("look", overhear("Through the bars, Dunleavy and Kroll, too busy with each other to look my way. I keep my head down and my ears open."), [NF("knows_debt")]),
    I("talk", overhear("I keep my mouth shut and my ears open. Through the bars, Dunleavy and Kroll aren't looking my way."), [NF("knows_debt")]),
    I("look", M("\"You look rested, Dunleavy. Pay somebody off?\"", speaker="Kroll"), [F("bribed")]),
    I("look", M("Dunleavy, staring at his phone like it owes him money. Kroll, staring at me like I do.")),
    *same_as(I("hand", DLG("\"Done, Mulvaney? Or are you growing gills?\"", [
        CH("Done. Take me back.", [M("Cuffs through the bars, the walk back down the tier, and the door bangs shut behind me.", sfx="door_slam"), *TO_EVENING, ARRIVE("cell", AT_DOOR, **DOOR)]),
        CH("Not yet.", [M("\"Two minutes. Wash, don't talk.\"", speaker="Kroll")]),
    ])), "talk", "move"),
    *[I("use_item", M("With Kroll standing right beside him? Not a chance."), item=x) for x in ("stamp_book", "ruiz_marker")],
    # the fold's own words at each edge (the panel's round 12: one sentence answered eight objects); here, not with Kroll watching
    I("use_item", M("Bend cutlery against the bars, with Kroll on the other side of them? I'll find an edge he can't see."), item="spork"),
    *[I("use_item", M("Kroll's on the other side of these, swinging his baton. Not here. Not ever here."), item=x) for x in ("hacksaw_blade", "wrapped_blade")],
], color=NAV, label="Bars (back)"))

add(obj("shower_head", "Shower", "A push-button shower head.", 430, 80, 100, 300, [
    I("look", M("A push-button shower: thirty seconds of water per push, either boiling or freezing, never anything in between. Steam rolls off the tiles.")),
    I("hand", M("I push the button. Thirty seconds of scalding rain. I'm cleaner than I've been in a week, and twice as pink.")),
    I("talk", M("I sing in the shower. \"Jailhouse Rock.\" Kroll bangs the bars. Critics.")),
]))

add(obj("shower_drain", "Drain", "A round floor drain.", 446, 606, 74, 44, [
    I("use_item", [M("I wedge the scoop under the drain grate and step on the handle. It folds flat with a crack I feel in my teeth: stiff enough to turn a screw."),
                   REM("spork"), ADD("bent_spork")], item="spork"),
    I("look", M("A floor drain, and caught in its grate, a big clump of dark hair from a hundred men's showers. Disgusting. Also exactly the color of mine."), [NF("hair_taken")]),
    I("look", M("A drain. Clean, now. You're welcome, Blackmarsh.")),
    # before Preacher's answer Gus has no plan, so he leaves the shower block's makings where they are (it keeps the
    # start → plan sent proof in reach: no head, dummy or mirror shakedown before there is a reason for them)
    I("hand", M("A clump of a hundred men's hair. I'm not touching that without a very good reason, and I haven't got one. Yet."), [NF("reply_read")]),
    I("hand", [M("I peel the clump of hair out of the grate. It comes away in one horrible piece. I hold my breath and pocket it. Ugh. Ugh. Necessary. Ugh."), ADD("hair_clump"), SF("hair_taken")], [NF("hair_taken")]),
    I("hand", M("Once was enough. Once was more than enough.")),
    I("talk", M("I am not talking to a drain. I have standards. They're low, but I have them.")),
], color=ITEMC))

NO_PLAN_SOAP = M("Shoes leaves a bar in every stall. I don't need soap. I need a plan, and Preacher's working on that.")
def take_soap():
    return [M("I take the soap. Shoes stocks these by the case. One bar won't be missed, and one is all a head needs."), ADD("soap_bar"), HIDE("soap_on_dish"), SF("soap_taken")]

add(obj("soap_on_dish", "Soap", "A fresh bar of white soap in the dish.", 595, 340, 30, 30, [
    I("look", M("A fresh bar of soap, white and brick-shaped, the kind Shoes leaves in every stall.")),
    I("hand", NO_PLAN_SOAP, [NF("reply_read")]),
    I("hand", take_soap()),
    I("talk", M("\"Don't drop the... no. Not doing that joke.\"", speaker="Gus")),
], color=ITEMC, sprite=sp("dish_soap", 12, 9)))

add(obj("soap_dish", "Soap Dish", "A small steel soap dish.", 567, 315, 56, 40, [
    I("look", M("A steel soap dish, and in it a fresh bar of soap."), [NF("soap_taken")]),
    I("hand", NO_PLAN_SOAP, [NF("soap_taken"), NF("reply_read")]),
    I("hand", take_soap(), [NF("soap_taken")]),
    I("look", M("An empty soap dish. Shoes will fill it again on Thursday.")),
    I("hand", M("Empty. Even the soap got out.")),
    I("talk", M("I've got nothing to say to a dish. It's got nothing to say back. We understand each other.")),
]))

add(obj("shower_mirror", "Loose Mirror", "A small steel mirror hanging by one screw.", 701, 159, 59, 164, [
    I("look", M("A little steel mirror, hanging crooked by its last screw. Somebody got three out with their fingernails. The fourth won the argument.")),
    I("hand", M("One screw holds it. My fingernails won't turn it. I need something flat and stiff.")),
    I("talk", M("\"Mirror, mirror, on the wall...\" It wobbles. That's as far as it gets.", sfx="mirror_rattle")),
    I("use_item", M("The spork's too flimsy straight. If it were folded double, it'd make a decent screwdriver."), item="spork"),
    *[I("use_item", [M("That would turn the screw. But a mirror down my jumpsuit is thirty more days if they find it, and I've got no use for one. Yet."),
                     M("Once Preacher's told me what he has in mind, it'll still be hanging here next shower day.")],
        [NF("reply_read")], item=x) for x in ("bent_spork", "hook_line")],
    *[I("use_item", [M(f"{opening} fits the screw slot. A quarter turn, a squeak, another, and the mirror drops into my hand."),
                     M("Polished steel, the size of a paperback, and it throws the light like a signal lamp. Into the jumpsuit it goes."),
                     ADD("steel_mirror"), HIDE("shower_mirror"), SHOW("mirror_gone"), SF("mirror_taken"), SCORE("mirror", 2)], item=x)
      for x, opening in (("bent_spork", "The folded spork handle"), ("hook_line", "The spork on the end of my line"))],
], color=ITEMC))

add(obj("mirror_gone", "Screw Holes", "Where the mirror used to hang.", 731, 376, 85, 177, [
    I("look", M("A pale square of tile and four screw holes where the mirror used to hang. Guards watch men in a shower, not walls. I'm counting on it.")),
    I("hand", M("Nothing left to unscrew.")),
    I("talk", M("\"You won't be missed.\" The tiles agree.")),
], visible=False, sprite=sp("mirror_gone", 172, 356, scale=0.5, filter="none")))

add(obj("mop_cart", "Mop Bucket", "Shoes's mop bucket on wheels.", 150, 262, 153, 399, [
    I("look", M("Shoes's mop bucket, with a mop that has seen things. The water's gray and has seen things too.")),
    I("hand", M("I give it a push. It squeaks across the tiles and bumps the wall. Kroll looks round. I look innocent. I'm very good at looking innocent; I had a whole trial's practice.", sfx="cart_squeak")),
    I("talk", M("\"Long day?\" The mop drips. Yes.")),
]))

add(obj("shower_fan", "Extractor Fan", "A fan behind bars, high on the wall.", 61, 28, 101, 158, [
    I("look", M("A barred window with an extractor fan, turning slow, sucking steam out into the sky. Even the steam gets out of here before I do.")),
    I("hand", M("Twelve feet up, barred and spinning. No.")),
    I("talk", M("\"Take me with you.\" The fan hums. It's heard that one before.")),
]))

V["showers"] = view("showers", "Shower Block", None, (560, 650),
    ["shower_fan_blades", "shower_drips", "shower_bars", "shower_head", "shower_drain", "soap_dish", "soap_on_dish",
     "shower_mirror", "mirror_gone", "mop_cart", "shower_fan", "shower_dunleavy", "shower_kroll"],
    # the first shower walk, Kroll has a word for him on the way in (the panel's round 11; a first-time line: the
    # proof folds its flag), then the guards' talk
    on_enter=[IF([NF("heard_old_cell")], [SF("heard_old_cell"), M("\"Preacher's old cell, Mulvaney. Four years he scratched at that grille. I watched him do it. I'll watch you.\"", speaker="Kroll")]),
              IF([NF("knows_debt")], [M("Outside the bars, Dunleavy and Kroll are talking in low voices. Something about money.", position="top")])],
    hints=[
    H("Ten minutes alone in a stall, with the guards talking outside. Listen, and look around."),
    H("That mirror has one screw left. Something flat and stiff would turn it: a spork, folded double.", [NF("mirror_taken")],
      "One screw, no screwdriver. What have you got that could be made flat and stiff?"),
    H("Soap and hair: everything a head needs.", [F("mirror_taken"), ANY(NF("hair_taken"), NF("soap_taken"))], nudge="A face needs something pale and something hair-colored."),
    H("Listen in: look at the guards through the bars.", [NF("knows_debt")], "Guards talk like nobody's listening. Somebody is."),
])

# ── THE PIPE CHASE ───────────────────────────────────────────────────────
# The ending: Gus walks through the open gate into the arch and is gone, the passage fills with the grey dawn light
# (the chase's lighting_variants on `escaped`), and only then do the closing lines play, out in the marsh.
# The owner's ending painting (backgrounds/raw/ending_marsh_raw.webp → build_backgrounds.py): once it's in, the closing
# lines play over it in the `marsh` view. The painting is empty: Gus (wading, gus_king) and the drone (marsh_drone) are
# sprites (build_marsh.py), so the drone circles him and dips on the first line, and with the king in his pocket he
# raises it as he says so (the sheet plays once and holds the king up). Gus himself stays hidden from the pipe onwards.
# The win card's picture is the marsh with both pasted in (ending_marsh_card.webp).
MARSH = have("backgrounds/ending_marsh.webp")
WIN_LINE = ("I walked out of the Hole at Blackmarsh Supermax through a 1911 steam tunnel. Behind me, an old man flushed a toilet"
            " for an hour and a half, and for once in thirty-one years, Preacher won something. So did I.")
# VOICES (exact line text -> clip) is loaded at the top: spoken choices need it
WIN_HEAD, WIN_TAIL = WIN_LINE.split(" Preacher won")   # the spoken line names him Preacher; the card, as the player knew him
def win_card(king=False):
    """The ending's card is about people, not points (the panel's round 8): Preacher is Abel Tate to a player who
    thanked him by name, Danny's letter if it went, and Shoes's radio either way (the score badge keeps the points).
    One game_over: the card's later parts are its epilogue, each where its condition holds. The voice is on the part
    whose words it says (WIN_LINE reads the reason with "Preacher won …"; the engine plays the first shown part's
    voice), so the Abel ending stays silent until the owner records its own take, never says the wrong name."""
    return {**WIN("Free", WIN_HEAD, epilogue=[
        {"when": [F("called_abel")], "text": "Abel Tate won" + WIN_TAIL},
        {"when": [NF("called_abel")], "text": "Preacher won" + WIN_TAIL, **({"voice": VOICES[WIN_LINE]} if WIN_LINE in VOICES else {})},
        {"when": [F("letter_sent")], "text": "Danny wrote back the same week, to D-14, Blackmarsh. It came back stamped NO SUCH INMATE."},
        {"when": [F("thanks_passed")], "text": "In the chow hall, Tank never heard from Abel. He didn't need to."},
        {"when": [F("radio_returned")], "text": "On D-tier, a tinny saxophone played Shoes through the night shift."},
        {"when": [NF("radio_returned")], "text": "Somewhere on D-tier, Shoes pushed his cart through the night shift in silence. I still owe that man a band."},
    ], **({"image": "backgrounds/ending_marsh_card_king.webp"} if king and have("backgrounds/ending_marsh_card_king.webp") else
          {"image": "backgrounds/ending_marsh_card.webp"} if have("backgrounds/ending_marsh_card.webp") else
          {"image": "backgrounds/ending_marsh.webp"} if have("backgrounds/ending_marsh.webp") else {}))}

LINE_OUT = M("I crawl out of the outfall pipe into the reeds and the cold. The sky over the marsh is going gray. A buzz overhead: the drone circles me once and dips.")
KING_LINE = M("I find the bread king in my pocket and hold it up so the drone's camera can see it. Tell him, kid. The white side won.")
LETTER_LINE = M("Danny will have my letter by Tuesday, from Preacher's mail sack. After a cheeseburger, I'll be right behind it.")
BROTHER_LINE = M("First thing out here, after a cheeseburger: find my brother and tell him we're even.")
SIREN_LINE = M("Behind me, faint across the water, the six o'clock count siren starts to wail. One short. Kroll searched my cell. He never thought to search the wall.",
               sfx="siren_distant")   # make_audio.py: a distant two-tone wail with a long tail
def in_turn(lines, last):
    """The closing lines one after another, then `last` (the win) once the final line is said: each beat waits for
    the line before it (after_voice: its clip, or its reading time while it has none; the marsh's voices are an owner
    ask), so nothing here is timed by hand."""
    beats = [BEAT_(*([lines[0]] if isinstance(lines[0], dict) else lines[0]))]
    beats += [BEAT_(m, after_voice=True, wait=0.4) for m in lines[1:]]
    beats.append(BEAT_(*last, after_voice=True, wait=0.3))
    return SEQ(*beats, in_view=False)
KING_UP = [SF("king_up"), PLAY_ANIM("gus_king")] if MARSH else []
WIN_END = [win_card()]
WIN_END_KING = [win_card(king=True)]   # the card's picture as the ending leaves him: the king held high (build_marsh.py)
LINES_AFTER = [IF([HAS("white_king")],
                  [IF([F("letter_sent")], [in_turn([KING_UP + [KING_LINE], LETTER_LINE, SIREN_LINE], WIN_END_KING)],
                                          [in_turn([KING_UP + [KING_LINE], BROTHER_LINE, SIREN_LINE], WIN_END_KING)])],
                  [IF([F("letter_sent")], [in_turn([LETTER_LINE, SIREN_LINE], WIN_END)],
                                          [in_turn([BROTHER_LINE, SIREN_LINE], WIN_END)])])]
# the drone's loop around him (bottom centre, 960x720): out left, over his head, round the right and back, dipping low
DRONE_LOOP = [(560, 150), (610, 128), (715, 118), (820, 130), (865, 160), (815, 192), (715, 204), (612, 190), (650, 214), (700, 226)]
# the first line (voiced) as the marsh comes up and the drone circles; the rest after its voice (the marsh has no way out)
ESCAPE_LINES = [SEQ(BEAT_(*([MOVE_OBJ("marsh_drone", DRONE_LOOP, 5.5)] if MARSH else []), LINE_OUT),
                    BEAT_(*LINES_AFTER, after_voice=True, wait=0.3), in_view=False)]
AT_GATE = (330, 606, "up")
# what he pictures, not hears: the valve's roar has swallowed the flushing (the panel's round 12 caught the contradiction)
GATE_BREATH = "Somewhere above me, under the roar, an old man's arm is giving out. I can't hear it. I know it anyway."
# the night count's warning, read by Gus (voice batch 5): the patrol plays its clip with the line (patrols[].warn_voice)
KROLL_WARN = "Footsteps on the tier, and keys. The count. Kroll's coming: into the bunk, or leave somebody in it."
# through the gate, then into the dark: the walk's own `then`, so it stays in step if the walk's seconds change
ESCAPE = [{"type": "traverse", "path": [list(AT_GATE[:2]), [336, 592], [342, 578]], "seconds": 1.3, "sprite_set": "walk", "facing": "up",
           "then": [START_HIDING, SF("escaped"), DELAY(1.1, ([VIEW("marsh")] if MARSH else []) + ESCAPE_LINES)]}]

add(obj("chase_dark", "Darkness", "Pitch black.", 0, 0, 960, 720, [
    # the line in the dark, then the light (the panel's round 12: the tunnel lit before "I can't see my own hand")
    I("hand", [lit_after("I fumble the penlight out of my sock pocket.")], [HAS("penlight")]),
    I("look", [lit_after("Black. I can't see my own hand. Good thing that sock had a light in it.")], [HAS("penlight")]),
    I("look", M("Black. Total. I can hear pipes ticking, water dripping, and far off, something hissing like a kettle the size of a house.")),
    I("hand", M("I feel my way along a pipe. It's warm, then wet, then I bang my head. I'm not going anywhere blind.")),
    I("move", M("I'm not crawling blind. Something in that sock was a light."), [HAS("penlight")]),
    I("move", M("I'm not crawling anywhere I can't see. I'll find the way back through the wall and that's it.")),
    I("talk", M("\"Hello?\" Hello. Hello. Hello. The echo's huge. So is the dark.")),
    I("use_item", light_up(), item="penlight"),
], color="rgba(0,0,0,0.85)", label="Darkness (use the penlight)"))

add(obj("chase_hole", "Way Back", "The hole back into my cell.", 60, 430, 85, 155, [
    I("look", M("The square of my cell, behind me, striped by the floodlight. I'm not going back. Probably.")),
    I("move", [M("I wriggle back through the wall into D-14. The dummy doesn't look up."), VIEW("cell_night")]),
    I("hand", M("I put a hand on the brick lip. My cell's on the other side, a short crawl back if I walk into it. Not yet.")),   # Move is the door verb
    I("talk", M("\"Preacher?\" Faint, through the pipes: a flush. A thumbs-up, in plumbing.")),
    I("use_item", light_up(), [NF("chase_lit")], item="penlight"),
], color=NAV, label="← Cell"))

add(obj("left_gate", "Iron Gate", "A rusted gate across the left passage.", 225, 150, 225, 400, [
    # the long look once (gate_seen), then short ones that keep the map's clue
    I("look", [M("An asylum gate, rust welded to rust, with a padlock as big as my fist. Past it, cold air and the river. Birdie's map has a little sun drawn this way."), SF("gate_seen")], [ST("left_gate", "locked"), HAS("tunnel_map"), NF("gate_seen")]),
    I("look", [M("An asylum gate, rust welded to rust, with a padlock as big as my fist. Past it, the brick passage runs down toward cold air and the smell of the river."), SF("gate_seen")], [ST("left_gate", "locked"), NF("gate_seen")]),
    I("look", M("Padlocked. The map's little sun is this way."), [ST("left_gate", "locked"), HAS("tunnel_map")]),
    I("look", M("Padlocked. Past it, cold air and the river."), [ST("left_gate", "locked")]),
    I("look", M("The gate hangs open. The passage beyond slopes down toward the river, and the gray light at the end of it is getting stronger.")),
    I("hand", M("Padlocked. I rattle it. A shower of rust and a very old bat. No give."), [ST("left_gate", "locked")]),
    I("move", M("The gate's padlocked. The padlock's older than my grandfather, and a lot harder to argue with."), [ST("left_gate", "locked")]),
    I("move", ESCAPE),
    I("hand", ESCAPE),
    I("use_item", M("Left: the river, and a little sun. Right: a fire, and NO, underlined twice. Left it is."), item="tunnel_map"),
    I("use_item", M("Rust, a padlock the size of my fist, and brick sloping down beyond. Light doesn't open locks. Steel does."), [ST("left_gate", "locked")], item="penlight"),
    I("talk", M("I whisper \"thank you\" to whoever built a tunnel to the river in 1911.")),
    # the climax (the panel's round 8): the cell taught that noise needs cover, and down here nobody flushes for him.
    # Under the valve's roar the saw goes unheard; without it, one warning stroke, then the death.
    I("use_item", [M("Ten minutes, and the shackle parts with a clank. The lock swings open on its hasp, and the gate groans open."),
                   SS("left_gate", "open"), SHOW("gate_open"), SCORE("padlock", 1),
                   # a breath before the marsh: Gus pictures Preacher's arm giving out, then the bed check up there (he
                   # can't hear Kroll a hundred feet up through the valve's roar: the panel's round 10)
                   M(GATE_BREATH),
                   M("Right about now, Kroll's torch is walking across my bunk. Across the hair from the drain. And stopping."),
                   M("\"Sleep tight yourself, Sergeant.\"", speaker="Gus")],
      [ST("left_gate", "locked"), F("chase_cover")], item="wrapped_blade"),
    I("use_item", [M("The first stroke shrieks off the brick. Up the crawlspace, faint: Kroll's keys stop walking. I freeze. Too loud. Down here there's nobody to flush for me.", sfx="saw_rasp"),
                   SF("padlock_warned")], [ST("left_gate", "locked"), NF("padlock_warned")], item="wrapped_blade"),
    I("use_item", DIE("Echo Chamber", "A hacksaw in a brick tunnel is a church organ. Sergeant Kroll followed the hymn straight down your hole. Find yourself some racket first: these pipes are full of it."),
      [ST("left_gate", "locked")], item="wrapped_blade"),
    I("use_item", M("Bare, the blade bites my palm. The strip of sheet is still round the other one."), [ST("left_gate", "locked")], item="hacksaw_blade"),
], state="locked", color=NAV, label="Left: gate", walk_to=AT_GATE))

# the valve wheel painted on the left-hand pipes: the tunnel's racket, the cover the padlock needs
VALVE_OPEN = "I put my whole back into the wheel. A quarter turn, then a long wet roar fills the tunnel. Under it, nobody hears a thing. Thanks for the lesson, Abel."
add(obj("valve_wheel", "Valve Wheel", "A rusted valve wheel on the left-hand pipes.", 60, 165, 110, 100, [
    I("look", M("A valve wheel, rusted stiff, on a pipe stenciled BOILER RETURN. Open that and this tunnel would scream like a kettle."), [NF("chase_cover")]),
    I("look", M("The boiler return, wide open and roaring. Under that, nobody hears a thing.")),
    # (the round 16 panel cut the beat after it, "I can't hear the flushing any more": three hearing lines in 30 s)
    I("hand", [M(VALVE_OPEN, sfx="valve_roar"), SF("chase_cover")], [NF("chase_cover")]),
    I("hand", M("It's open as far as it goes, and roaring. Any more and I'd be the one with the steam bath.")),
    I("talk", M("\"Sing, you old kettle.\" It does.", sfx="valve_roar"), [F("chase_cover")]),
    I("talk", M("\"Got any noise in you?\" The pipe ticks, which is a yes.")),
    I("use_item", M("It isn't the wheel that wants cutting. It's the padlock, once something's louder than the saw."), item="wrapped_blade"),
], color=NAV, walk_to=(235, 648, "left")))

# the swung-open gate stays behind Gus (it anchors lower than his start spot and drew over him)
add(obj("gate_open", "Open Gate", "The gate, swung open.", 341, 653.3, 267, 410, [], visible=False,
        sprite=sp("gate_open", 532, 812, scale=0.5, pass_through=True, filter="none")))   # depth-sorted: the leaf swings toward us, so it is drawn over him behind it (round 17)

add(obj("right_passage", "Right Passage", "A hot, hissing tunnel lit orange.", 527, 122, 240, 497, [
    I("look", M("Heat, hiss and an orange glow. On Birdie's map: a little fire, and NO, underlined twice."), [HAS("tunnel_map")]),
    I("look", M("Heat. Hiss. An orange glow and a pressure gauge with its needle well into the red. Birdie's map has a little fire drawn here, and an X through it.")),
    I("hand", M("The pipe at the entrance is hot enough to fry an egg. Two eggs.")),
    I("move", [M("Two steps in and the heat slaps my face. A valve somewhere ahead coughs like it's clearing its throat. I back out. NO, underlined twice."), SF("steam_warned")], [NF("steam_warned")]),
    I("move", DIE("Steam Bath", "You took the right-hand tunnel toward the glow. The asylum's boiler house was never shut off, and a 1911 steam valve chose that moment to remember its job. Read the map: left, toward the river.")),
    I("talk", M("The tunnel hisses back. I don't speak boiler, but I know a threat when I hear one.", sfx="steam_hiss")),
    I("use_item", M("Birdie's map has a fire drawn here, and NO, underlined twice. I believe the map."), item="tunnel_map"),
], color="rgba(230,120,40,0.35)", label="Right: glow"))

add(obj("chase_pipes", "Pipes", "Sweating iron pipes.", 440, 0, 120, 180, [
    I("look", M("Iron pipes, sweating, ticking, and roaring now where I opened the boiler return."), [F("chase_cover")]),
    I("look", M("Iron pipes, sweating, ticking. Somewhere up there, an old man is flushing for me. Down here, the only racket is whatever these pipes have in them."), [F("cover")]),
    I("look", M("Iron pipes, sweating, ticking. Somewhere up there, Preacher's asleep. He's earned it.")),
    I("hand", M("Warm. I give them two knocks. Two knocks come back.", sfx="pipe_knock")),
    I("talk", M("\"Thank you, Preacher.\" The pipes gurgle. Close enough.")),
]))

V["chase_dark"] = view("chase_dark", "The Pipe Chase", None, (230, 650), ["chase_glow", "chase_steam_dark", "chase_hole", "chase_dark"], facing="right",
    hints=[H("It's pitch black. Click the penlight in your items, then click anywhere in the dark.",
             nudge="It's dark. You brought something for that.")])
V["chase"] = view("chase", "The Pipe Chase", None, (230, 650), ["chase_steam", "chase_drip", "chase_hole", "chase_pipes", "valve_wheel", "left_gate", "gate_open", "right_passage"], facing="right",
    # Preacher's flushing, felt (the panel's round 11): the first time the tunnel is lit, he's tiring (a first-time
    # line: the proof folds its flag)
    on_enter=[IF([NF("heard_flushing")], [SF("heard_flushing"), M("Up the crawlspace, faint: flush... flush. Slower than before. He's tiring.")])],
    hints=[
    H("Read the map in your items: left or right?"),
    H("The map says left, to the river. The left gate's padlocked, and you still have a wrapped blade.", [ST("left_gate", "locked")], nudge="Birdie's map is very sure of itself. The way it points is locked."),
    H("A saw down here echoes up to the tier. Open the valve wheel on the left-hand pipes first: its roar covers the saw.", [ST("left_gate", "locked"), F("padlock_warned"), NF("chase_cover")],
      "In the cell, Preacher's flushing covered the saw. What down here could make a racket?"),
    H("The valve's roaring. Now saw the padlock with the wrapped blade.", [ST("left_gate", "locked"), F("chase_cover")],
      "The valve's roar fills the tunnel. Cut while it does."),
    H("Through the gate, toward the river.", [ST("left_gate", "open")], nudge="The way's open."),
])

# ── THE CHOW HALL (step-down: three evening meals) ──────────────────────
KITCHEN_STEEL = ANY(HAS("steel_spoon"), HAS("pie_tin"))
add(obj("metal_detector", "Metal Detector", "A walk-through metal detector at the door.", 767, 145, 183, 250, [
    I("look", M("A walk-through metal detector at the only door, a CO beside it with a wand. Since the spoons went missing, they check every man going out for kitchen steel.")),
    # one warning, then the death
    *same_as(I("hand", DLG("\"Done, Mulvaney?\"", [
        CH("Done. Walk me back.", [IF([KITCHEN_STEEL], [IF([NF("detector_warned")],
            [M("I'm two steps from the arch when I feel the steel against my ribs. That thing will sing. Put it back where I found it first."), SF("detector_warned")],
            [DIE("Beep Beep", "The metal detector at the chow hall door went off like a fire alarm, and the CO found the kitchen's steel on you before you'd cleared it.")])],
            [M("The bell. Trays up, one line, through the detector. The CO wands my pockets for kitchen steel and waves me on. The long walk back, and D-14's door bangs shut. Back to the quiet.", sfx="door_slam"), SF("tank_standing", "false"), ARRIVE("cell", AT_DOOR, **DOOR)])]),
        CH("Not yet.", [M("\"Bell's soon. Eat.\"", speaker="CO")]),
    ])), "talk", "move"),
    # the obvious tries on the CO at the arch (round 14 Veteran): his wand is for exactly these
    I("use_item", M("Show the man with the wand the exact thing his wand is for? I keep my jumpsuit zipped and my face boring."), item="pie_tin"),
    I("use_item", M("I keep the spoon flat against my wrist and walk the long way round the CO. Not today."), item="steel_spoon"),
    I("use_item", M("Stamps, in front of the whole hall, to a CO who owes nobody? It's Dunleavy who has the debt, not this one."), item="stamp_book"),
], color=NAV, label="Detector (back)"))

add(obj("serving_line", "Serving Line", "The steam table, and Shoes behind it.", 331, 298, 412, 204, [
    I("look", M("The serving line: steam trays, a sneeze guard nobody has ever sneezed on politely, and Shoes in a hairnet, waving a ladle like a conductor.")),
    I("hand", M("I take a tray. Chili mac. It's mostly mac. The chili is a rumor.", sfx="tray_clank")),
    I("talk", RANDOM(
        "\"Corner table's Ruiz. Runs the book. Half the COs owe him. Don't sit there unless you've got something he wants.\"",
        "\"Big fella at the left table is Tank. Give Tank your cornbread. Everybody gives Tank their cornbread.\"",
        "\"Detector by the door's new. They lost a whole drawer of spoons. Now they wand you for kitchen steel.\"")),
    I("use_item", [M(SHOES_MAGIC, sfx="radio_sax", speaker="Shoes"),
                   M(SHOES_STAMPS, speaker="Shoes"),
                   REM("fixed_radio"), ADD("stamp_book"), SF("radio_returned"), SCORE("radio_fixed", 2), SCORE("stamps", 1)], item="fixed_radio"),
    I("use_item", M("Shoes sees the shape under my jumpsuit and gets very interested in his steam tray. \"Didn't see that, D-14. Don't make me see it twice.\""), item="pie_tin"),
    I("use_item", M("\"Put that back where it lives,\" Shoes says out of the side of his mouth, still scooping. \"They wand you, then they wand me.\""), item="steel_spoon"),
    I("use_item", M("Shoes winces at his dead radio. \"Don't show me the body, D-14. Bring it back breathing.\""), item="broken_radio"),
    I("use_item", M("Shoes turns the dial. Nothing. \"Nice and shiny, and still dead. One of them battery tabs is gone, man.\""), item="cleaned_radio"),
]))

add(obj("kitchen_door", "Kitchen Door", "A swinging door with a porthole.", 75, 169, 126, 300, [
    I("look", M("The kitchen door, with a porthole window greasy enough to fry on. Through it: steam, knives on chains, and a cook singing opera.")),
    I("hand", M("A CO by the wall clears his throat. I let go of the door like it's hot. It is, a bit.")),
    I("move", M("Inmates on step-down don't go in the kitchen. That's the deal, and the CO's face says it twice.")),
    I("talk", M("Through the porthole, the cook hits a high note. I applaud. He bows.")),
]))

add(obj("dish_cart", "Dish Cart", "A cart of stacked aluminum pie tins.", 209, 300, 122, 197, [
    I("look", M("A cart of aluminium pie tins, stacked and scrubbed so shiny you could signal a ship with one. Which is a thought.")),
    I("hand", [M("I slide a pie tin under my shirt. Cold, shiny, and very, very metal. The detector by the door is going to love this."),
               M("Shiny's good. Shiny that can't get past a detector is just a pie tin."), ADD("pie_tin")], [NHAS("pie_tin")]),
    I("hand", M("One's plenty. One might already be one too many.")),
    I("talk", M("\"Lemon meringue, Thursdays?\" The cart doesn't answer. Carts never do.")),
    I("use_item", [M("I slide the tin back onto the stack. The CO's still watching the clock. I think."), REM("pie_tin")], item="pie_tin"),
]))

add(obj("left_table", "Steel Table", "A steel table bolted to the floor.", 0, 511, 328, 201, [
    I("look", M("A steel table, bolted down, with stools bolted down, and somebody's spoon left behind on it. A real steel spoon, not a spork. In here that's jewellery."), [NHAS("steel_spoon"), NF("spoon_gone")]),
    I("look", M("A steel table, bolted down. Tank's table. Everything on it is Tank's, including, if he decides so, me.")),
    I("hand", [M("I palm the spoon. Real steel. Preacher did his mortar with one of these. Getting it past that detector is another story."),
               M("And the mortar's done anyway. What that grille wants is a hacksaw, not a spoon."),
               ADD("steel_spoon"), SF("spoon_gone"), HIDE("spoon_on_table")], [NF("spoon_gone")]),
    I("hand", M("I wipe the table. Old habits.")),
    I("talk", M("I say grace. Tank stares. I add a line about Tank.")),
    I("use_item", [M("I set the spoon back on the table, casual, like I was admiring the craftsmanship."), REM("steel_spoon"), SF("spoon_gone", "false"), SHOW("spoon_on_table")], item="steel_spoon"),
]))

add(obj("tank", "Tank", "A very large man at the left table.", 130, 510.7, 162, 113, [
    I("look", M("Tank: six-foot-six, arms like the pipes in my wall, and a stack of cornbread in front of him donated by everyone with sense.")),
    I("hand", M("I am not touching Tank. Nobody touches Tank.", sfx="tray_clank")),
    I("use_item", M("Tank looks at it, looks at me, goes back to his cornbread.", sfx="tray_clank"), item="fixed_radio"),   # his spoon comes down on the tray: a warning
    I("use_item", M("I tilt the pie tin so Tank can see himself in it. He checks a front tooth and goes back to eating."), item="pie_tin"),
    I("use_item", M("Tank eats cornbread with his hands. A spork at this table is an insult he decides not to hear."), item="spork"),
    I("use_item", M("Tank already has a spoon. By the size of him he's had several of everybody's."), item="steel_spoon"),
    I("use_item", M("Tank weighs the stamp book in a hand the size of the tray and gives it back. At this table, cornbread spends better."), item="stamp_book"),
    I("talk", DLG("\"That your cornbread?\"", [
        # a new meal each visit, so the kindness can be repeated and nothing remembers it (no bit in the proof)
        CH("\"It's your cornbread, Tank.\"", [M("I slide it over. Tank nods once. In here that's a friendship. I'll take it."),
                                             M("\"Your neighbor. The old man. Took care of me my first year. You get him something nice.\"", speaker="Tank")]),
        # the near miss: Tank gets up (tank_stand, below) and stays on his feet, glaring, until Gus leaves the hall
        CH("\"Get your own.\"", [SF("tank_standing"), M("\"...Kidding. Obviously.\"", speaker="Gus"),
                                  M("\"Next time, new man.\"", speaker="Tank"),   # his answer waits for both of Gus's lines
                                  SF("tank_warned")], [NF("tank_warned")]),
        CH("\"Get your own.\"", [DIE("Food Fight", "You told Tank to get his own cornbread. Tank got his own cornbread, and then he got yours, and then you woke up in the infirmary with thirty more days in the Hole. Everybody gives Tank their cornbread.")], [F("tank_warned")]),
        CH("\"Look! A guard!\"", [M("Tank doesn't look. Tank laughs, a sound like a truck starting, and takes the cornbread anyway. Fair.")]),
    ])),
], color=PERSON, sprite=sp("chow_tank", 81, 42, 13, 1.5), visible_when=[NF("tank_standing")]))
# Tank on his feet after the near miss (build_props.py people_v2: the owner's second people sheet), in his seat's place:
# the same table edge under him, the same answers while he stands; he sits again by the next meal
add(obj("tank_stand", "Tank", "A very large man, standing.", 130, 510.7, 150, 216, copy.deepcopy(the("tank")["interactions"]),
        color=PERSON, sprite=sp("chow_tank_stand", 75, 81), visible_when=[F("tank_standing")]))

def ruiz_takes_radio():
    return [M("I hand him Shoes's little radio. Sorry, Shoes. I'll owe you a saxophone. Ruiz clicks it on and closes his eyes for a whole bar."),
            M("\"Dunleavy's marker. Paid in full. Tell him who paid it.\"", sfx="paper_tear", speaker="Ruiz"),
            REM("fixed_radio"), ADD("ruiz_marker"), SF("marker_given")]

def ruiz_radio_confirm():
    """Giving Ruiz the radio costs Shoes his (and the stamps' points): asked first, by talk or by hand."""
    return DLG("Shoes's radio. He's been waiting on it since Tuesday, and he was going to pay me in stamps. Give it to Ruiz anyway?", [
        CH("Give Ruiz the radio.", ruiz_takes_radio()),
        CH("Not yet. Shoes first, maybe.", [M("I keep the radio in my pocket. Ruiz doesn't even look up.")])])

def ruiz_choices():
    return [
        CH("\"Any of the guards on your books?\"", [M("\"Dunleavy. Three hundred, by Friday. A tired man, Dunleavy. Tired men pay late.\"", speaker="Ruiz"), SF("knows_debt"), SCORE("debt", 2)], [NF("knows_debt")]),
        CH("\"What would it take to clear Dunleavy's marker?\"", [M("\"Clear it? Ha. My cell is quiet as a coffin, Mulvaney. Bring me music and I'll tear the page out.\"", speaker="Ruiz"),
                                                                 M("\"What Dunleavy does then is between him and his conscience. And you.\"", speaker="Ruiz")], [F("knows_debt"), NF("marker_given")]),
        # the trade costs Shoes his radio (and the stamps' three points): Gus says so before it's done, so it's a choice
        CH("\"Here. It plays.\"", [ruiz_radio_confirm()], [HAS("fixed_radio"), NF("marker_given")]),
        CH("\"Heard anything about birds over the yard?\"", [M("\"Birds? Every month, birds. Some carry phones. Some carry worse. A wise man watches the camera, and waves at the trees when it isn't watching.\"", speaker="Ruiz")]),
        CH("\"Never mind.\"", [M("\"Mm.\"", speaker="Ruiz")]),
    ]

# in front of his table, side-on to him, clear of the CO at the detector (the floor nearest Ruiz put Gus over him)
AT_RUIZ = (640, 660, "right")   # his figure spans x 583-697, left of the CO (705-823)
add(obj("ruiz", "Ruiz", "A neat man at the corner table.", 890, 510.7, 128, 155, [
    I("look", M("Ruiz: pressed jumpsuit, reading glasses, a little notebook, and nobody within three seats of him unless invited. He runs the book. Half the guards owe him money.")),
    I("hand", M("I keep my hands to myself. Ruiz has a three-seat moat, and I can't swim.")),
    I("talk", DLG("\"Our business is done, D-14. Enjoy your evening.\"", ruiz_choices()[3:]), [F("marker_given")]),
    I("talk", DLG("\"D-14. The new man in Preacher's old hole. Sit, if you have business.\"", ruiz_choices())),
    I("use_item", ruiz_radio_confirm(), [NF("marker_given")], item="fixed_radio"),
    I("use_item", M("\"Stamps I have, Mulvaney. What I don't have is music. My cell is quiet as a coffin.\"", speaker="Ruiz"), item="stamp_book"),
], color=PERSON, sprite=sp("chow_ruiz", 64, 58), walk_to=AT_RUIZ))   # writing in his notebook, at Tank's size (build_props.py people_v2)
# Their shins and sandals under the tables (build_props.py seated_legs), so they read as sitting, not as busts on the
# table top (owner, Dec 5 2026); shown with the man (visible_with), answering like him
for _who, _x, _y in (("tank", 131, 640), ("ruiz", 891, 634.7)):
    add(obj(f"{_who}_legs", the(_who)["name"], f"{the(_who)['name']}'s feet under the table.", _x, _y, 74, 67,
            copy.deepcopy(the(_who)["interactions"]), color=PERSON, sprite=sp(f"chow_{_who}_legs", 37, 25, pass_through=True),
            visible_with=_who, **({"walk_to": AT_RUIZ} if _who == "ruiz" else {})))

add(obj("chow_clock", "Clock", "A big wall clock behind a cage.", 441, 111, 77, 97, [
    I("look", M("A wall clock in a cage. Twenty minutes per meal. The minute hand moves like it's on step-down too.")),
    I("hand", M("Caged. Like the rest of us. At least it's going somewhere.")),
    I("talk", M("\"Slow down.\" It doesn't. Typical.")),
]))

V["chow_hall"] = view("chow_hall", "Chow Hall", None, (540, 640),
    ["chow_shoes", "chow_guard", "serving_line", "kitchen_door", "dish_cart", "left_table", "spoon_on_table", "tank", "tank_stand", "ruiz", "tank_legs", "ruiz_legs",
     "chow_clock", "metal_detector"],
    hints=[
    H("Twenty minutes with other people. Talk to them: Shoes on the line, Ruiz in the corner, and be nice to Tank."),
    H("Ruiz holds Dunleavy's debt. Ask him what would clear it.", [NF("marker_given"), NF("bribed"), F("knows_debt")], "Debts have owners. Somebody in this room keeps a book."),
    H("Ruiz wants music. Shoes's radio plays, once it's fixed.", [HAS("fixed_radio"), NF("marker_given")], nudge="Ruiz's cell is too quiet. You have something that isn't."),
    H("Anything metal sets off the detector at the door. Put it back where you found it before you leave.", [KITCHEN_STEEL], nudge="That detector at the door doesn't like kitchen steel."),
])

if MARSH:   # a picture to watch, not a room to walk: no floor, nothing to click; Gus (hiding since the pipe) is the gus_king
    # sprite, wading where the first painting had him, arms down until the king goes up (build_marsh.py prints the fields)
    add(obj("gus_king", "Gus", "Me, knee-deep in the marsh.", 721, 577, 102, 240, [], color=PERSON,
            sprite=sp("gus_king", 51, 90, 4, 2.5, loop=False, pass_through=True, frame_when=[{"when": [NF("king_up")], "frame": 0}])))
    add(obj("marsh_drone", "Drone", "The drone.", 614, 160, 84, 35, [], color=PERSON,
            sprite=sp("marsh_drone", 42, 13, 2, 8, pass_through=True)))
    V["marsh"] = {"id": "marsh", "name": "The Marsh", "background_key": "ending_marsh", "background_file": "backgrounds/ending_marsh.webp",
                  "character": {"x": 718, "y": 640, "facing": "up", "sprite_set": "idle"}, "objects": ["gus_king", "marsh_drone"], "hints": [],
                  "enter_fade": 2.5, "ambient_text": "", "camera_drift": {"zoom": 1.03, "seconds": 24},
                  "sprite_filter": "brightness(0.72) saturate(0.8) sepia(0.25)"}   # first light: the sprites as dim and warm as the dawn
views = [V[v] for v in ("cell", "cell_night", "yard", "showers", "chase_dark", "chow_hall", "chase") + (("marsh",) if MARSH else ())]


# ═════════════════════════════════════════════════════════════════════════
# 3. ITEMS, COMBINATIONS, FLAGS
# ═════════════════════════════════════════════════════════════════════════
items = [
    inv_item("styrofoam_cup", "Styrofoam Cup", "Breakfast's cup. It bends, but it holds water.", "tube", "A styrofoam cup. Holds coffee, water, or the contents of a toilet bowl, scoop by scoop."),
    inv_item("butter_foil", "Butter Foil", "A butter-pat wrapper, licked clean. Shiny side out.", "chip", "A square of foil, licked clean. Thin, shiny, and it conducts electricity, which is more than most things in here do."),
    inv_item("spork", "Spork", "Standard issue. Plastic, so nobody gets ideas.", "knife", "A spork. Half spoon, half fork, all disappointment. Folded double, the handle would be stiff."),
    inv_item("bent_spork", "Bent Spork", "My spork, folded double. Stiff as a screwdriver now.", "wrench", "The handle's folded double: flat, stiff, about the width of a screw slot."),
    inv_item("blanket_thread", "Blanket Thread", "Ten feet of gray wool, picked out of my blanket.", "rope", "Ten feet of gray thread. On its own it won't go anywhere: it needs something heavy on the end."),
    inv_item("bread_pawn", "Bread Pawn", "Chewed, dried, heavy as a sinker. It'll drag a line.", "gem", "A white pawn of chewed bread, dried hard as a knuckle. A tiny, heavy, edible paperweight."),
    inv_item("fishing_line", "Fishing Line", "Thread with a pawn on the end. It travels under doors.", "rope", "Thread and a weight: a line. Flick it under a door and it'll travel."),
    inv_item("hook_line", "Hook Line", "The line, with the spork tied on to grab things.", "rope", "The line with the bent spork tied on as a hook. Still slides under doors. Now it grabs things, too."),
    inv_item("kite", "Kite", "Pencil numbers, folded into a triangle. His hand leans left.", "note", "Rows of numbers in pencil: 124:7:7, 23:4:9, 91:5:3... Chapter, verse, word. It's a book code, and I know which book.",
         examine_first=[I("look", M(f"Preacher's kite, decoded: {KITE_TEXT}"), [F("kite_read")])]),
    inv_item("reply_kite", "Preacher's Answer", "1:3:7 and on. This time he doesn't say which book.", "note", "Preacher's answer, in numbers: 1:3:7, 27:1:4, 18:28:2... Chapter, verse, word, like before.",
         examine_first=[I("look", M(f"Preacher's answer, decoded: {REPLY_TEXT}"), [F("reply_read")])]),
    inv_item("danny_letter", "Letter to Danny", "Three lines. Took me two years.", "document", "Three lines to Danny. Took me two years and one night to write. Preacher can get it into the mail."),
    inv_item("pencil_stub", "Pencil Stub", "Two inches of pencil, sharpened with my thumbnail.", "matches", "Two inches of pencil. In the Hole that's a printing press."),
    inv_item("order_kite", "Order Kite", "Blades, a light, a map. In God's own numbers.", "document", "Two hacksaw blades, a light, a map of whatever's under this floor. In numbers. Folded small."),
    inv_item("broken_radio", "Broken Radio", "Shoes's transistor radio. Not a peep out of it.", "box", "A little transistor radio. I pop the battery door: the contacts are green with corrosion, and one tab has snapped clean off. Two problems. Both fixable."),
    inv_item("toothpaste", "Toothpaste", "Commissary toothpaste. Gritty as sand.", "tube", "Gritty. Mildly abrasive. My old boss cleaned battery terminals with this stuff."),
    inv_item("cleaned_radio", "Cleaned Radio", "Shoes's radio. Clean contacts, one tab still missing.", "box", "The contacts shine now. But one tab's still snapped off. Something thin and metal could bridge the gap."),
    inv_item("fixed_radio", "Fixed Radio", "Shoes's radio, playing. Keep it low.", "antenna", "It crackles, then a saxophone. Shoes is going to cry."),
    inv_item("stamp_book", "Book of Stamps", "Twenty stamps from Shoes. A down payment, if I've got the nerve.", "card", "Twenty stamps. Not a fortune, but real money in here, if you know who needs it."),
    inv_item("steel_mirror", "Steel Mirror", "Four screw holes and a bent corner. It still catches the sun.", "mirror", "Polished steel the size of a paperback. It throws the light like a signal lamp."),
    inv_item("soap_bar", "Soap", "A new bar of white soap. Soft enough to shape.", "box", "A brick of white soap. Soft enough to shape, if you add something to it."),
    inv_item("hair_clump", "Hair", "Shower-drain hair. I don't think about whose.", "tendril", "Dark hair, a hundred men's worth. I hold it at arm's length. It looks like mine from a distance, which is the point."),
    inv_item("toilet_paper", "Toilet Paper", "One gray roll. Two-ply would be a miracle.", "scroll", "One roll. Soaked, it'd mold like clay."),
    inv_item("wet_paper", "Wet Paper", "Soaked toilet paper. Gray mush, ready to shape.", "flask", "Papier-mâché, Hole edition. It needs something to bind it."),
    inv_item("blank_head", "Blank Head", "A bald soap-and-paper head. It needs hair.", "crystal", "A head the size of mine, pale and bald, with a thumbprint nose. It needs hair."),
    inv_item("dummy_head", "Dummy Head", "Me, from the neck up. In the dark, anyway.", "badge", "Soap face, drain hair, a thumbprint nose. My mother would cry."),
    inv_item("sheet_strip", "Sheet Strip", "Torn cotton. Wrapped tight, it makes a grip.", "rope", "A long strip of sheet. Good for bandages, or a grip."),
    inv_item("hacksaw_blade", "Hacksaw Blades", "Two hacksaw blades, no handle. Mind the teeth.", "knife", "Two hacksaw blades, no handle. The teeth bite my fingers just holding them. They need a grip."),
    inv_item("wrapped_blade", "Wrapped Blade", "A blade with a sheet grip. The spare rides in the wrap.", "weapon", "Two blades: one wrapped for a grip, the spare tucked in the wrap. Now I can saw without sawing myself."),
    inv_item("penlight", "Penlight", "From the drop. A beam the size of a dime, and it works.", "flashlight", "A penlight. Click: a beam the size of a dime. In the Hole, that's the sun.",
         examine_first=[I("look", [M("Of course. The penlight."), *light_up()], [INV("chase_dark")])]),   # Look at it in the dark: it lights the tunnel
    inv_item("steel_spoon", "Steel Spoon", "Chow-hall steel. The detector would love it.", "knife", "A steel spoon. Heavy, real, and exactly the kind of metal a metal detector was built for."),
    inv_item("pie_tin", "Pie Tin", "Bright enough to signal with. Exactly what the wand looks for.", "mirror", "An aluminium pie tin, polished like a mirror. A signal lamp in a pinch. Also metal. Very, very metal."),
    inv_item("ruiz_marker", "Dunleavy's Marker", "Dunleavy's debt on Ruiz's page, marked PAID.", "note", "A notebook page: DUNLEAVY, $300, crossed out twice and marked PAID in Ruiz's tidy hand. Worth more than stamps to the right man."),
    inv_item("white_king", "White King", "Bread, rubbed pale. Birdie will know what it means.", "gem", "The white king, molded out of bread by a patient man. When I'm out, I hold it up for Birdie. The white side won."),   # icon: a stand-in from the pawn (build_props.py) until the owner's
    inv_item("tunnel_map", "Tunnel Map", "Left, a river and a little sun. Right, a fire and NO.", "map", "Birdie's drawing, from the county records: my cell, a crawlspace, a ladder, a junction. LEFT goes to the river outfall, with an X and a little sun. RIGHT has a little fire drawn on it and the word NO, underlined twice."),
]

combinations = [
    combo("blanket_thread", "bread_pawn", "fishing_line", "I tie the thread round the pawn's neck. Thread and weight: a fishing line, Hole style.", then=[SCORE("line", 2)]),
    combo("fishing_line", "bent_spork", "hook_line", "I tie the bent spork to the end of the line: a hook. It'll still slide under a door, and now it'll grab what it finds."),
    combo("broken_radio", "toothpaste", "cleaned_radio", "I scrub the green crust off the contacts with a dab of gritty toothpaste. They come up shining. One tab is still snapped off, though."),
    combo("cleaned_radio", "butter_foil", "fixed_radio", "I fold the foil into a tight little strip and wedge it in where the tab snapped. Click: static, then a saxophone. I turn it off before Kroll hears."),
    combo("wet_paper", "soap_bar", "blank_head", "I knead the soap into the wet paper until it holds a shape, and sculpt a head. A thumb for a nose. It's pale, bald and frankly upsetting."),
    combo("blank_head", "hair_clump", "dummy_head", "I press the hair onto the head while the soap's still tacky. It's me. A worse-looking me, from the door, in the dark.", then=[SF("dummy_made")]),
    combo("hacksaw_blade", "sheet_strip", "wrapped_blade", "I wrap the strip tight round one end of a blade and tuck the spare in the wrap. A handle. Now I can saw without sawing myself."),
    # near misses: a line instead of the generic one, and nothing is used up (the result is an input, already held)
    combo("toilet_paper", "soap_bar", "toilet_paper", "Dry paper and soap just crumble. Wet, though, this would hold a shape.", consumes=False),
    combo("soap_bar", "hair_clump", "soap_bar", "Hair needs something to stick to. Something head-shaped, first.", consumes=False),
    combo("kite", "pencil_stub", "kite", "Write on his kite? My answer gets its own paper, once I know what I'm asking for.", consumes=False),
    combo("wet_paper", "hair_clump", "wet_paper", "Hair on sludge just sinks in. It needs the soap kneaded through first.", consumes=False),
    combo("broken_radio", "butter_foil", "broken_radio", "The tab's only half of it. These contacts are green right through: no strip of foil talks through that. Clean them first.", consumes=False),
    combo("blanket_thread", "spork", "blanket_thread", "Too light. It'd float on the draft under the door. A line wants something heavy on the end.", consumes=False),
    combo("blanket_thread", "styrofoam_cup", "blanket_thread", "A cup on a string. It'd skate under the door and stop dead on the first bump. It wants weight.", consumes=False),
    combo("blanket_thread", "butter_foil", "blanket_thread", "Foil weighs less than the thread does. Something heavy, Gus.", consumes=False),
    combo("fishing_line", "spork", "fishing_line", "Straight, it just dangles. Folded double, it'd hook.", consumes=False),
    combo("hacksaw_blade", "blanket_thread", "hacksaw_blade", "Thread round a blade just cuts itself. I need a strip of cloth, something wide.", consumes=False),
    combo("steel_mirror", "toothpaste", "steel_mirror", "It's polished already. Any brighter and it'd signal on its own.", consumes=False),
]

flags = {f: "false" for f in ["eyes_shut", "shoes_paying", "went_out", "cover", "knocked", "met_preacher", "kite_received", "kite_read", "order_sent", "pencil_given",
         "radio_given", "radio_returned", "knows_debt", "bribed", "signal_sent", "drone_dropped", "sock_got", "tray_kept", "thread_taken",
         "strip_taken", "soap_taken", "pawn_taken", "hair_taken", "mirror_taken", "chase_lit"]}
flags.update(DAY.flags())   # time and sched (went_out and cover are already in, false)
flags.update({f: "false" for f in ("yard_met", "crawl_warned", "tank_warned", "escaped", "shoes_heard", "shoes_bye")})
flags.update({"chow_privilege": "false", "chow_left": "3", "ate_chow": "false", "spoon_gone": "false", "marker_given": "false"})
flags.update({f: "false" for f in ("detector_warned", "saw_warned", "light_warned", "cam_warned", "goodbye_said", "dummy_made")})
flags.update({f: "false" for f in ("kroll_jab_warned", "reply_book", "padlock_warned", "chase_cover", "called_abel")})
flags["slip_day"] = "old"   # "new" on the morning the step-down slip comes (its line reads it; set before the lines play)
flags["kroll_grace"] = "false"   # Kroll lets the first catch on his round go with a warning
flags["on_the_pipe"] = "false"   # Preacher's first pipe scene, and 20 s after it: the yard call waits (always false in the proof)
flags.update({f: "false" for f in ("heard_old_cell", "heard_flushing")})   # first-time lines (folded by the proof)
flags.update({f: "false" for f in ("reply_read", "grille_known", "tunnels_known", "shakedown_done", "shake_warned", "mirror_stashed",
                                   "letter_written", "letter_sent", "steam_warned")})


# ═════════════════════════════════════════════════════════════════════════
# 4. ART WIRING (sprite-only objects; frame sizes are what the build_*.py scripts print)
# ═════════════════════════════════════════════════════════════════════════
# ── Gus's poses: shown in his place while they play (see one_hero_pose()); hotspot = the sprite's screen size ──
for oid, x, y, w, h, cols, fps, scale, extra in [
        ("gus_kneel_bail", 590, 612, 65, 95, 2, 2, 2.0, {}),
        ("gus_kneel_talk", 590, 612, 65, 95, 1, 0, 2.0, {}),
        ("gus_saw", 482, 600, 70, 90, 4, 4, 2.0, {}),
        ("gus_lie_back", 197, 570.7, 113, 70, 2, 0, 2.0, {"frame_when": [{"when": [F("eyes_shut")], "frame": 1}]}),   # along the bunk; frame 1 eyes shut (build_lie_bunk.py)
        ("gus_lie_side", 218, 530, 121, 45, 1, 0, 2.0, {}),
        ("gus_sit_edge", 319, 661.3, 67, 122, 1, 0, 2.0, {}),   # sitting on the bunk's edge, between lying and standing (build_bunk_sit.py)
        ("gus_slot", 760, 640, 75, 122, 1, 0, 2.0, {}),
        ("gus_crouch", 760, 640, 75, 122, 1, 0, 2.0, {}),
        ("gus_crawl", 486.5, 596, 80, 109, 4, 2, 2.0, {"loop": False}),
        ("gus_mirror", AT_PINES[0], AT_PINES[1], 63, 145, 2, 2, 2.0, {}),
        ("gus_hook", 465, 600, 60, 138, 2, 2, 2.0, {}),
        # the bunk's in-between poses that exist (build_bed_poses.py → sprites/bed_poses.json; BED_UP, BED_DOWN)
        *[(oid, *b["anchor"], b["frame_width"], b["frame_height"], 1, 0, 2.0, {}) for oid, b in BED_POSES.items()]]:
    o = add(obj(oid, "Gus", "Me.", x, y, int(w * scale), int(h * scale / 0.75), [], visible=False, color=PERSON,
                sprite=sp(oid, w, h, cols, fps, scale, pass_through=True, **extra)))
    if oid == "gus_crawl":
        o["layer"] = "front"     # in front of the open grille's sprite, which anchors lower
    if oid in BED_EXIT:
        o["exit_steps"] = BED_EXIT[oid]   # how he gets up from this bunk pose when a click walks him off

# ── the guards' faces at the door window ──
# Sierra style: only the painted slit shows them (5 x 47 game px, build_people.py); in conversation their talking head
# sits beside the line (PORTRAITS below). Bottom-centre anchors on the slit: by day game x 415-419, at night x 417-421, bottom y 108.
SLIT_DAY, SLIT_NIGHT = (835, 288), (839, 288)
for who, name, face, (x, y) in (("dunleavy", "Dunleavy", "face_dunleavy", SLIT_DAY), ("kroll", "Kroll", "face_kroll_night", SLIT_NIGHT), ("kroll_day", "Kroll", "face_kroll", SLIT_DAY)):
    add(obj(f"{who}_face", name, f"{name}, at the door window.", x, y, 10, 123, [], visible=False, color=PERSON,
            sprite=sp(face, 5, 47, 8, 2, pass_through=True)))

# Dunleavy waiting to be paid (owner, Dec 5 2026: the stamps were "a pixel thing", and the window looked like Shoes):
# his own face at the window instead of Shoes's, exactly while he's due (PAY_DUE), his uniform through the open slot,
# a hotspot as big as the glass, and every part of the door takes the payment. Shoes is back once Dunleavy's paid.
_door = the("cell_door")["interactions"]
PAYS = [copy.deepcopy(i) for i in _door if i["verb"] == "use_item" and YARD_DAY in (i.get("when") or [])
        and i["item"] in ("stamp_book", "ruiz_marker")]
assert len(PAYS) == 2, len(PAYS)
for _i in PAYS:
    _i["when"] = [c for c in _i["when"] if c != MORNING and c != YARD_DAY] + PAY_DUE
YARD_KNOCK = next(copy.deepcopy(i) for i in _door if i["verb"] == "hand" and i.get("when") == [MORNING, YARD_DAY, NOT_OUT])
_pay_with = {i["item"]: i["then"] for i in PAYS}
add(obj("dunleavy_waiting", "Dunleavy", "Dunleavy, at the door window, waiting to be paid.", *SLIT_DAY, 10, 123, [
    I("look", M("Not Shoes: Dunleavy, at the glass. He keeps glancing down the tier, then back at me. A man waiting to be paid.")),
    *PAYS,
    I("talk", [DLG(DUNLEAVY_ASKS, speaker="Dunleavy", choices=[
        CH("Twenty stamps. A down payment.", copy.deepcopy(_pay_with["stamp_book"]), [HAS("stamp_book"), F("knows_debt")]),
        CH("Ruiz says your debt's clear.", copy.deepcopy(_pay_with["ruiz_marker"]), [HAS("ruiz_marker")]),
        CH("Just the yard.", copy.deepcopy(YARD_KNOCK["then"][-1]["choices"][0]["then"])),
        CH("Not yet.", [M("\"Clock's ticking, Mulvaney.\"", speaker="Dunleavy")]),
    ])]),
    *same_as(I("hand", copy.deepcopy(YARD_KNOCK["then"])), "move"),
    *[I("use_item", M("Shoes's radio goes back to Shoes, and it's Dunleavy at the glass this morning. Shoes comes by tomorrow."), item=x)
      for x in ("broken_radio", "cleaned_radio", "fixed_radio")],
], color=PERSON, sprite=sp("face_dunleavy", 5, 47, 8, 2, hit_min=90), walk_to=AT_DOOR, visible_when=PAY_DUE))
add(obj("dunleavy_waiting_body", "Dunleavy", "Dunleavy, through the food slot.", 832, 466.7, 36, 70, [
    I("look", M("Dunleavy's shirt buttons, through the food slot. He's in no hurry to move along.")),
    *copy.deepcopy(PAYS),
], color=PERSON, sprite=sp("dunleavy_in_slot", 18, 53, pass_through=True), visible_with="dunleavy_waiting",
    visible_when=[ST("tray", "full")]))
# the rest of the door takes the payment too, first; while only Shoes is there it says so (not "nobody's there")
def _shoes_not_dunleavy(item):
    return [I("use_item", M("That's Shoes at the slot, not Dunleavy. Dunleavy's business waits for a yard-day morning, when he works the door."),
              [MORNING, NOT_OUT, SHOWN("shoes_face"), F("knows_debt")], item=item),
            I("use_item", M("That's Shoes at the slot. He's the one paying me in stamps, not the other way round."), [MORNING, NOT_OUT, SHOWN("shoes_face")], item=item)]
NOT_SHOES = [I("use_item", M("Shoes's radio goes back to Shoes, and it's Dunleavy at the glass this morning. Shoes comes by tomorrow."), PAY_DUE, item=x)
             for x in ("fixed_radio",)]
for _oid in ("door_window", "food_slot", "tray", "shoes_face"):
    _o = the(_oid)
    _o["interactions"][:0] = ([copy.deepcopy(i) for i in PAYS] + copy.deepcopy(NOT_SHOES)
                              + _shoes_not_dunleavy("stamp_book") + _shoes_not_dunleavy("ruiz_marker"))
the("door_window")["interactions"].insert(0, I("look", [M("Through the wired glass: Dunleavy, not Shoes. He's waiting on me."), M(DUNLEAVY_ASKS, speaker="Dunleavy")],
                                                PAY_DUE))

# ── what's out there (the owner's pictures; each goes in once its file exists, nothing shows before) ──
# Look shows a close-up of what's out there, then he says what he sees: the slit window (the marsh; backgrounds/raw/
# window_<light>_raw.webp) and the door's wired glass (the tier; door_window_<light>_raw.webp), each read by
# build_backgrounds.py like a room. Day pictures for the cell by day, night ones at night (none until it exists).
# The door's morning Look is Shoes at the glass, not the empty tier: no close-up there. The slit window zooms on
# every Look, mornings too (the two windows are the only things that zoom: glass you look through).
def closeup_on_look(oid, pic_name, skip_when=None):
    pics = {light: f"backgrounds/{pic_name}_{light}.webp" for light in ("day", "night") if have(f"backgrounds/{pic_name}_{light}.webp")}
    for inter in next(o for o in objects if o["id"] == oid)["interactions"]:
        if inter["verb"] != "look" or (skip_when and skip_when in inter.get("when", [])):
            continue
        if any(c.get("type") == "object_visible" for c in inter.get("when", [])):
            continue   # a face in the glass: the words are about the face, not the empty tier behind it
        light = "day" if any(c.get("view") == "cell" for c in inter.get("when", [])) else "night"
        pic = pics.get(light)   # never the day picture at night: the words would contradict it
        if pic:
            then = inter["then"] if isinstance(inter["then"], list) else [inter["then"]]
            inter["then"] = [{"type": "show_closeup", "image": pic}] + then
closeup_on_look("slit_window", "window")
closeup_on_look("door_window", "door_window", skip_when=MORNING)
# the ending's picture, the marsh at first light (backgrounds/raw/ending_marsh_raw.webp): win_card() puts it on the win

# ── props and people (build_props.py, build_people.py) ──
byid = {o["id"]: o for o in objects}
def answers_as(at, own=()):
    """A person standing at something answers clicks the way that thing does, after his own answers (advkit's
    answers_like: no copy that one of his own, or an earlier copy, always wins over)."""
    return kit.answers_like(list(own), byid[at]["interactions"])

add(obj("spoon_on_table", "Spoon", "A steel spoon left on the table.", 240, 554.7, 65, 43, [], color=ITEMC,
        sprite=sp("spoon_on_table", 128, 68, scale=0.5, pass_through=True)))
add(obj("dunleavy_smoke", "Dunleavy", "Dunleavy, outside the gate.", 108, 701.3, 125, 533, answers_as("yard_gate"), color=PERSON,
        # unpaid he's on duty, radio in hand; paid, he smokes slow (the loop's cigarette and puff)
        sprite=sp("dunleavy_smoke", 64, 201, 20, 2, frame_when=[{"when": [NF("bribed")], "frame": 16}])))
add(obj("camera_head", "Camera", "A security camera on a pole.", 609, 218.7, 85, 100, [], color=PERSON,
        sprite=sp("yard_camera", 46, 42, 14, 0, pass_through=True, sync_cycle="camera_sweep")))
add(obj("shower_fan_blades", "Fan", "An extractor fan behind bars.", 104, 152, 38, 87, [], color=PERSON,
        sprite=sp("shower_fan", 18, 32, 4, 8, pass_through=True)))
# a drop from the shower head's face to the tiles, drawn by code (build_idle_life.py shower_drip)
add(obj("shower_drips", "Drips", "Water dripping.", 477, 570.7, 18, 437, [], color=PERSON,
        sprite=sp("shower_drip", 9, 164, 16, 8, pass_through=True)))
# idle life for the still rooms (scripts/build_idle_life.py: drawn by code from the rooms' colours, one sprite pixel
# per game pixel): dust in the window light, a moth at the bulb, boots passing the door gap at night, steam and a drip
# in the tunnel, and the boiler's glow breathing in the dark
for oid, name, sheet, x, y, w, h, cols, fps, extra in [
        ("cell_dust", "Dust", "cell_dust", 380, 410.7, 44, 60, 16, 3, {}),
        ("cell_moth", "Moth", "cell_moth", 482, 96.0, 50, 34, 12, 6, {}),
        ("door_gap_light", "Light Under the Door", "door_gap", 832, 674.7, 46, 32, 24, 3, {}),
        ("chase_steam", "Steam", "chase_steam", 648, 602.7, 104, 130, 12, 4, {}),
        ("chase_steam_dark", "Steam", "chase_steam", 648, 602.7, 104, 130, 12, 4, {"filter": "brightness(0.35) saturate(0.7)"}),
        ("chase_drip", "Drip", "chase_drip", 513, 581.3, 9, 146, 16, 8, {}),
        ("chase_glow", "Glow", "chase_glow", 652, 613.3, 100, 80, 8, 3, {"filter": "none"})]:
    o = add(obj(oid, name, "", x, y, int(w * 2.0), int(h * 2.0 / 0.75), [], color=PERSON,
                sprite=sp(sheet, w, h, cols, fps, pass_through=True, **extra)))
    if oid == "door_gap_light":
        o["layer"] = "floor"
# The door is knockable (someone outside answers a knock: the yard or showers hour, step-down chow): light under the
# door with a guard's boots standing in it (build_idle_life.py door_waiting; the owner's ask, Dec 5 2026). The same
# conditions as the door's own answers, so the picture is always in step with it.
KNOCKABLE = [ANY(ALL(MORNING, NOT_OUT), ALL(EVENING, F("chow_privilege"), NF("chow_left", "0"), NF("ate_chow")))]
add(obj("torch_spot", "Torchlight", "", *TORCH_IN[0], 72, 37, [], visible=False, layer="front",
        sprite=sp("torch_spot", 36, 14, pass_through=True, filter="none")))
o = add(obj("door_waiting", "Light Under the Door", "", 832, 674.7, 92, 85, [], color=PERSON,
            sprite=sp("door_waiting", 46, 32, 8, 2, pass_through=True), visible_when=KNOCKABLE))
o["layer"] = "floor"
add(obj("chow_shoes", "Shoes", "Shoes, behind the counter.", 600, 357.3, 108, 123, answers_as("serving_line"), color=PERSON,
        sprite=sp("chow_shoes", 56, 46, 13, 1.5)))
# The sneeze guard's top rail (game rows 112-117) in front of Shoes, cut from the painting: with the pans hiding him
# below row 134 he reads as standing behind the counter, not cut into it (owner, Dec 5 2026). The baseline keeps Gus,
# whose feet are always on the floor below it, in front.
# a failed try names the room it happens in (the panel's round 16: ~1,300 item x thing pairs fell through to two lines);
# each room's pool replaces setting.fallbacks.use_item there, so the two general lines come along. Unvoiced.
_GENERAL_USE = ["That doesn't go with that. Twenty years a mechanic, and I know a part that won't fit.", "I try it. Nothing. Wrong tool."]
ROOM_USE = {
    # (round 17: no {item} here, since the engine writes names in lower case and "the letter to danny" reads as a
    # template; every line true on any day, to what the room shows; ", Gus." in one room only)
    "cell": ["I hold it up to the {object}. Nothing. Give it a month and I'll be showing the furniture my things anyway.",
             "On the {object}? This cell has enough broken stuff in it."],
    "cell_night": ["That and the {object}, in the dark, with Kroll walking? No.",
                   "I feel it against the {object}. Nothing catches. I put it away before the light comes round."],
    "yard": ["Waving that at the {object}, under a camera. Smart.",
             "Not out here. It stays in my jumpsuit till it means something."],
    "showers": ["That and the {object}. Wet tile and a bad idea.",
                "Two guards at the bars, and I spend my water on the {object}? Think."],
    "chow_hall": ["Not in front of the CO. It stays zipped in my jumpsuit.",
                  "A handful of men eating, a CO with a wand, and I'm fooling with the {object}. Eat your tray, Gus."],
    "chase": ["No time for the {object}. The count doesn't wait for me.", "On the {object}? Keep moving."],
    "chase_dark": ["I fumble it at something I can't see. Light first.", "In this dark I can't even find my own feet."],
}
for _v, _lines in ROOM_USE.items():
    V[_v].setdefault("fallbacks", {})["use_item"] = _lines + _GENERAL_USE
V["chow_hall"]["foreground"] = [{"polygon": [[520, 298.7], [680, 298.7], [680, 314.7], [520, 314.7]], "baseline": 400}]
add(obj("chow_guard", "Guard", "The CO at the detector.", 764, 512, 138, 280, answers_as("metal_detector"), color=PERSON,
        sprite=sp("chow_guard", 78, 105, 15, 1.5)))
# the drone flies in from the treeline, hovers, drops the sock and leaves (32 frames at 8 fps, one-shot)
add(obj("drone_flyin", "Drone", "A small black drone.", 425, 266.7, 650, 267, [
    I("look", M("A black quadcopter, buzzing like a wasp. Birdie's bird.")),
    I("hand", M("Gone before I can even reach up.", sfx="drone_buzz")),
    I("talk", M("\"Thank you!\" I whisper. It's already going.")),
], visible=False, color=PERSON,
        sprite=sp("drone_flyin", 325, 100, 32, 8, loop=False)))
# Dunleavy and Kroll outside the bars, each his own sprite, idle loop and hotspot (build_props.py shower_guards; owner,
# Dec 5 2026), grown men at Gus's size or bigger (Dec 7 2026: Dunleavy 125 game px,
# Kroll 133 on his own sheet, Gus 120): a Look names the one you clicked; everything else answers like the bars (Hand/Talk: "Done?")
add(obj("shower_dunleavy", "Dunleavy", "Dunleavy, outside the bars.", 830, 712, 84, 333, answers_as("shower_bars", [
    I("look", M("Dunleavy, staring at his phone like it owes him money. Which, the way I hear it, it might."), [F("knows_debt"), NF("bribed")]),
    I("look", M("Dunleavy, looking rested. Paid men sleep."), [F("bribed")]),
]), color=PERSON, sprite=sp("shower_dunleavy", 56, 125, 20, 2)))
add(obj("shower_kroll", "Kroll", "Kroll, outside the bars.", 892, 704, 64, 355, answers_as("shower_bars", [
    I("look", M("Kroll, tapping his baton on his palm, staring at me like I owe him money."), [F("knows_debt")]),
    # his own answers first (the panel's round 11: the bars' answers were Dunleavy's and the bars')
    *[I("use_item", M("Pay Kroll? He'd take it, then take me, and then go looking for whoever I'm paying."), item=x) for x in ("stamp_book", "ruiz_marker")],
    I("use_item", M("Wave a spork at Sergeant Kroll? I'd like to keep my teeth."), item="spork"),
]), color=PERSON, sprite=sp("shower_kroll", 34, 133, 20, 2)))

# contact shadows: the people stand on the ground like Gus does (his is 52 wide at 0.55)
# (not Dunleavy: he stands outside the gate, feet hidden by its bottom rail, and a shadow on the cage floor floated in front of it)
for oid, w in (("preacher_yard", 46), ("chow_guard", 44)):
    next(o for o in objects if o["id"] == oid)["shadow"] = {"width": w, "height": 9, "opacity": 0.45, "offset_y": -2}

# ── room light: sprites drawn for a room get its light (sprites cut from the paintings carry it already: filter "none") ──
SPRITE_FILTER = {"cell_night": "brightness(0.62) saturate(0.7) sepia(0.2) hue-rotate(185deg)",
                 "chase_dark": "brightness(0.16) saturate(0.3)",      # Gus a silhouette in the dark, not warmer than it
                 "chase": "brightness(0.9)"}
for vid, f in SPRITE_FILTER.items():
    V[vid]["sprite_filter"] = f

# ── moving light: every room breathes a little (x, y are fractions of the picture; pulse_speed is in Hz) ──
def L(x, y, radius, color, alpha, speed, amount, phase=0):
    return {"x": x, "y": y, "radius": radius, "color": list(color), "alpha": alpha, "pulse_speed": speed, "pulse_amount": amount, "phase": phase}
LIGHT = {
    "cell": {"flicker": True, "lights": [L(0.5, 0.07, 0.32, (255, 232, 160), 0.16, 0.35, 0.2),            # the caged bulb, buzzing
                                         L(0.39, 0.25, 0.1, (210, 225, 255), 0.1, 0.12, 0.3, 1.0)]},       # daylight in the slit
    "cell_night": {"lights": [L(0.39, 0.25, 0.1, (170, 200, 255), 0.26, 0.11, 0.35),                         # floodlight in the slit, clouds across it
                              L(0.48, 0.8, 0.3, (150, 180, 255), 0.16, 0.09, 0.45, 2.0),                    # its stripe on the floor
                              L(0.885, 0.865, 0.09, (255, 214, 130), 0.3, 0.33, 0.65, 0.5),                 # the yellow line under the door: the tier lamp, people passing
                              L(0.876, 0.31, 0.05, (205, 222, 255), 0.26, 0.8, 0.55, 1.2),                  # the tier's night lamp buzzing in the door slit
                              L(0.62, 0.46, 0.11, (160, 190, 255), 0.13, 0.07, 0.25, 0.9),                  # floodlight spill on the shelf and the sink
                              L(0.5, 0.65, 0.09, (150, 180, 255), 0.12, 0.06, 0.3, 2.6)]},                  # and on the grille at the foot of the wall
    "yard": {"lights": [L(0.5, 0.08, 0.5, (255, 246, 215), 0.1, 0.05, 0.3),                                 # overcast sun, clouds passing
                        L(0.5, 0.32, 0.25, (230, 240, 210), 0.06, 0.09, 0.4, 1.5)]},
    "showers": {"lights": [L(0.5, 0.3, 0.35, (230, 240, 255), 0.14, 0.18, 0.45),                            # steam rolling
                           L(0.12, 0.18, 0.12, (220, 235, 255), 0.14, 0.25, 0.3, 0.7),                      # the fan's window
                           L(0.6, 0.62, 0.25, (210, 230, 250), 0.08, 0.13, 0.5, 2.2)]},
    "chow_hall": {"flicker": True, "lights": [L(0.5, 0.06, 0.5, (235, 255, 235), 0.1, 0.5, 0.08),          # tube lights humming
                                              L(0.55, 0.45, 0.25, (255, 220, 160), 0.08, 0.2, 0.3, 1.1)]},   # the steam table
    "chase": {"lights": [L(0.67, 0.5, 0.3, (255, 130, 40), 0.28, 0.22, 0.35),                               # the boiler, breathing
                         L(0.35, 0.45, 0.15, (170, 200, 230), 0.1, 0.07, 0.3, 1.3)]},                       # cold gray light past the gate
    "chase_dark": {"lights": [L(0.67, 0.5, 0.2, (255, 120, 40), 0.14, 0.24, 0.6),                           # the boiler's glow at the tunnel mouth, breathing
                              L(0.7, 0.62, 0.1, (255, 150, 60), 0.12, 0.5, 0.5, 1.7),                        # its embers flaring on the pipes
                              L(0.1, 0.72, 0.12, (150, 180, 255), 0.14, 0.1, 0.45)]},                       # the cell, behind
}
for vid, lighting in LIGHT.items():
    V[vid]["ambient_lighting"] = lighting
# evening in the cell: the slit glows orange and the low sun warms the bunk side (the stripe itself is the sunbar sprite)
V["cell"]["lighting_variants"] = [{"when": [EVENING], "lighting": {"flicker": True, "lights": [
    # (round 17: evening read as morning) dusk washes the room cool and dim, deepest on the left wall where the painted
    # daylight shaft falls, the slit glows orange, and the low sun lays its stripe on the floor
    L(0.5, 0.55, 0.75, (34, 26, 70), 0.2, 0.04, 0.08),
    L(0.14, 0.5, 0.32, (28, 22, 64), 0.22, 0.04, 0.08, 0.7),
    LIGHT["cell"]["lights"][0],
    L(0.39, 0.25, 0.06, (255, 150, 70), 0.32, 0.1, 0.25, 1.0),
    L(0.22, 0.75, 0.22, (255, 160, 80), 0.07, 0.06, 0.3, 0.4)]}}]
# The ending: once he's through the gate, the dawn comes up the passage he left by, and the boiler's glow sinks
V["chase"]["lighting_variants"] = [{"when": [F("escaped")], "lighting": {"lights": [
    L(0.67, 0.5, 0.22, (255, 130, 40), 0.14, 0.22, 0.35),
    L(0.33, 0.42, 0.32, (226, 210, 228), 0.34, 0.06, 0.25, 0.4),
    L(0.33, 0.72, 0.26, (250, 214, 190), 0.18, 0.08, 0.3, 1.1)]}}]
# Kroll's flashlight sweeps the cell while his round comes by
V["cell_night"]["lighting_variants"] = [{"when": [KROLL_NEAR], "lighting": {"lights": LIGHT["cell_night"]["lights"] + [
    L(0.875, 0.36, 0.2, (255, 236, 175), 0.32, 0.6, 0.4),
    L(0.3, 0.72, 0.2, (255, 236, 175), 0.2, 0.45, 0.7, 1.6)]}}]


# ═════════════════════════════════════════════════════════════════════════
# 5. THE SCENARIO
# ═════════════════════════════════════════════════════════════════════════
# "How it was made", counted from the repo so the card never goes stale: pictures = backgrounds/raw (less
# chow_hall_raw, which build_backgrounds.py merges) + backgrounds/edits + sprites/raw (less the agents' ref_* sheets);
# voiced lines = counted from the built scenario just before it is written (below).
def _count_files(rel, skip=lambda n: False):
    d = os.path.join(HERE, '..', rel)
    return sum(1 for n in os.listdir(d) if not n.startswith('.') and os.path.isfile(os.path.join(d, n)) and not skip(n)) if os.path.isdir(d) else 0
_PICTURES = (_count_files('backgrounds/raw', lambda n: n.startswith('chow_hall_raw')) + _count_files('backgrounds/edits')
             + _count_files('sprites/raw', lambda n: n.startswith('ref_')))
# voices cast = the distinct ElevenLabs voices in scripts/voice_cues.json (Preacher up the pipe and in the yard are one)
with open(os.path.join(HERE, "voice_cues.json")) as _f:
    _CAST = len({_v["voice_id"] for _v in json.load(_f)["voices"].values()})
_CAST_WORD = "zero one two three four five six seven eight nine ten eleven twelve".split()[_CAST] if _CAST <= 12 else str(_CAST)
# Look range (SCENARIO_SCHEMA → Look range): small print, a label, a tiny thing on a shelf or a face behind glass
# can't be made out from across the room, so a Look on one walks him into range first (game units, from his feet to
# the object's stand point; the rooms are small, so these only trigger from the far side). No default: walls, the
# window, the bunk, the light and the yard's far things are looked at from anywhere. cell and cell_night share these
# objects. Safe for the staged moments: a hero in hiding (the bunk, the saw, the opening's lie) looks from where he
# is; no ranged look sets state; and at night the count only asks whether the bunk is filled, not where he stands.
LOOK_RANGE = {
    # the cell: the shelf's small things, the mirror, the door's glass and slot, the blanket's loose hem
    "bible": 100, "chess_set": 170, "request_form": 150, "toilet_paper_roll": 150, "toothpaste_tube": 160,
    "cell_mirror": 150, "door_window": 190, "shoes_face": 180, "tray": 190, "door_gap": 160, "blanket": 160,
    # the yard, the showers, the chow hall (the spoon on the big table; Ruiz's notebook), the chase's stencil
    "dandelion": 140, "yard_drain": 140,
    "soap_dish": 140, "soap_on_dish": 140, "shower_drain": 130, "shower_mirror": 150, "mirror_gone": 150,
    "left_table": 140, "ruiz": 220, "kitchen_door": 160,
    "valve_wheel": 160,
}
for _oid, _r in LOOK_RANGE.items():
    the(_oid)["look_range"] = _r
# Talk range (SCENARIO_SCHEMA → Talk range): he walks up to a person before he talks to them, never across the room
# (owner, Dec 5 2026: "you should have to go up to somebody to talk to him"). Game units from his feet to the
# person's stand point (the floor nearest them); a hero in hiding talks from where he is (the bunk, the bowl).
TALK_RANGE = 60
for _oid in ("shoes_face", "dunleavy_waiting", "chow_shoes", "chow_guard", "tank", "tank_stand", "tank_legs", "ruiz", "ruiz_legs",
             "dunleavy_smoke", "preacher_yard", "shower_dunleavy", "shower_kroll"):
    the(_oid)["talk_range"] = TALK_RANGE

# Sprites that reach a frame edge on purpose (tools/check-pixel-art.py warns about any other figure cut off at a
# frame's top, left or right edge): patches cut from a room's painting, busts and props a frame edge crops on purpose
EDGE_OK = {
    "dummy_in_bunk": ["top", "right"], "food_slot_open": ["top", "right"], "grille_open": ["top", "right"],
    "mirror_gone": ["top", "left", "right"], "spoon_on_table": ["top", "left", "right"],   # patches of the painting
    "face_shoes": ["top", "left", "right"], "face_kroll": ["top", "left", "right"],        # talk patches over a face
    "face_kroll_night": ["top", "left", "right"], "face_dunleavy": ["top", "left", "right"],
    "shoes_in_slot": ["top", "left", "right"],     # only what the slot's opening shows of him
    "kroll_in_slot": ["top", "left", "right"], "dunleavy_in_slot": ["top", "left", "right"],
    "drone_flyin": ["top", "right"],               # flies in and out past the frame
    "shower_dunleavy": ["left", "right"], "shower_kroll": ["top", "left", "right"],   # each cut to his own slice of the corridor
                                                   # (Kroll's crown is under the gate's crossbar, drawn in front of him)
    "gus_sit_edge": ["right"],                     # the bunk's re-toned edge beside him, not Gus
    "shower_fan": ["left", "right"], "shelf_form": ["top", "left"], "shelf_toilet_paper": ["top", "left", "right"],  # small props with no outline
    "chow_ruiz": ["left", "right"], "chow_tank": ["left", "right"], "chow_tank_stand": ["left", "right"],   # busts behind the table
    "chow_tank_legs": ["top", "left", "right"], "chow_ruiz_legs": ["top", "left", "right"],   # shins under the table top
    "marsh_drone": ["top"],                        # its rotor blades are its top row
}
for _o in objects:
    _sp = _o.get("sprite") or {}
    _name = os.path.splitext(os.path.basename(_sp.get("file", "")))[0]
    if _name in EDGE_OK:
        _sp["edge_ok"] = EDGE_OK[_name]

# The status chip: "Day 3 · Evening · Tomorrow: showers · Write what you need": the day count (DAY's counter, +1 at
# every wake; the owner's ask, Dec 5 2026), the time of day, and the next goal (the furthest one reached wins;
# advkit.scenario.status_line). The day plan says what tomorrow brings, so a wait never looks like a mistake (the
# panel's round 8), except on the escape night, where "Tomorrow: showers" beside "Out tonight" read as a reason to
# wait (the panel's round 10).
TIMES = [
    *DAY.status_entries("morning", extra=[(PAY_DUE[1:], "Dunleavy's at the door"), ([NOT_OUT], "knock to go out")]),
    {"when": [EVENING, F("chow_privilege"), NF("chow_left", "0"), NF("ate_chow")], "text": "Evening · Chow: knock, {flag:chow_left} left"},
    {"when": [EVENING, F("chow_privilege"), NF("chow_left", "0")], "text": "Evening · Chow: {flag:chow_left} left"},
    *DAY.status_entries(("evening", "night"), tomorrow=True, fallback=True, tomorrow_labels={"yard": "yard", "showers": "showers"}),
]
TONIGHT = [t for t in TIMES if "Tomorrow:" not in t["text"]]   # the escape night: no day plan
# The middle goals (the panel's round 11): the mirror and Dunleavy's debt can come in either order, so each pair of
# them has its own line, and each only names what the player has already seen or been told.
GOALS = [
    ([F("sock_got")], "Out through the wall, tonight", TONIGHT),
    ([F("bribed"), F("mirror_taken")], "Signal the pines on a yard day"),
    ([F("bribed")], "A mirror from the showers, then the pines"),
    ([F("reply_read"), F("mirror_taken"), PAY_WITH], "Pay Dunleavy at the door, yard morning"),
    ([F("reply_read"), F("mirror_taken"), F("knows_debt")], "Dunleavy owes $300: find the money"),
    ([F("reply_read"), F("mirror_taken")], "Find out what Dunleavy wants"),
    ([F("reply_read"), PAY_WITH], "A shower mirror, and pay Dunleavy at the door"),
    ([F("reply_read"), F("knows_debt")], "A shower mirror, and $300 for Dunleavy"),
    ([F("reply_read")], "A mirror from the showers"),
    ([F("order_sent")], "Read Preacher's answer"),
    ([F("kite_read")], "Write what you need"),
    ([F("kite_received")], "Read Preacher's kite"),
    ([F("met_preacher")], "A line under the door"),
    ([], "Who's coughing next door?"),   # the opening: the wall, not the yard
]
STATUS_LINE = kit.status_line(TIMES, GOALS, prefix=DAY.counter_text(), first=[([F("escaped")], "Dawn · Free")])   # out in the marsh, not "Night"

# The opening: seconds of black with only the music (and the cell's bed) before the room fades up and Gus speaks
WAKE_HOLD = 2.8

scenario = {
    "schema_version": "1.0",
    "metadata": {
        "credits": "Sound: Cough (3) by OwlStorm (freesound.org/s/151217) and shaking chain link fence vibration by FartMuffin (freesound.org/s/571421), both CC0. Music and the other effects are synthesized stand-ins.",
        "id": "blackmarsh", "title": "Blackmarsh Supermax", "generated_by": "scripts/build_scenario.py",
        "description": "You're in the Hole at Blackmarsh Supermax. The man next door talks through the toilet, one guard owes money, and something is waiting out in the pines. Drawn like a 1990 VGA adventure.",
        "tagline": "Sixty days in the Hole, a guard with debts, and an old man on the other end of the toilet pipe.",
        "cover": "covers/cover_collage.webp",
        "cover_video": ["covers/cover_live.webm", "covers/cover_live.mp4"],   # the hover loop: tools/cover-video.mjs
        "author": "Adventure Engine", "difficulty": "medium", "estimated_minutes": 60,
        "difficulty_rating": 6, "play_time": "45–90 min", "rooms": 4,
        # what makes it distinct (SCENARIO_SCHEMA → Tags): chips on its card, later its Steam Workshop tags
        "tags": ["theme: prison break", "style: VGA pixel art", "feature: day loop", "feature: bribes and kites",
                 "feature: hiding", "feature: patrols", "style: voiced cast", "feature: passwords"],
        "showcase": True,   # one of the three Showcase adventures: a small badge on its card
        "version": "0.1",
        "made_by": "an AI agent, with some human love",
        "made_stats_title": "By the numbers",
        "made_stats": [
            {"n": "4", "label": "rooms, and a night run"},
            {"n": str(_PICTURES), "label": "pictures a person made in Gemini"},
            {"n": str(_CAST), "label": "voices a person cast"},
            {"n": "VOICED", "label": "VOICED_LABEL"},
            {"n": "DEATHS", "label": "ways to die"},
            {"n": "MAX_SCORE", "label": "points to earn"},
        ],
        "made_note": f"A person gave AI agents one prompt, and the agents designed, wrote, built and tested the game from it. The same person made every picture in Gemini from the agents' prompts and picked the keepers, cast the {_CAST_WORD} voices in ElevenLabs, and played it through again and again, sending back notes.",
    },
    "setting": {
        "initial_view": "cell",
        "ambient_text": "The Hole at Blackmarsh hums: a bulb, a pipe, a cough through the left wall.",
        "room_style": {"background_color": "#1c2a22", "wall_color": "#4a6b4f", "floor_color": "#5c5c57"},
        "max_score": 34,
        # the owner's talk box: a Sierra-style translucent box with a double rule, naming who speaks (message.speaker)
        "subtitle_style": "box",
        # a slow start: the music alone on black for WAKE_HOLD seconds (the owner: "let the music play for like 2-3 seconds
        # before you start anything"; the engine keeps the HUD, tips and clicks away during the hold), then the cell fades
        # up over 4 s (the owner found the quick fade abrupt) as Gus's first line starts (the opening's sequence, below)
        "wake": {"hold_seconds": WAKE_HOLD, "fade_seconds": 4.0},
        # milestones: the proof and the passwords start here; keep them (setting.passwords builds on them, scripts/passwords.py)
        # each sets the day number the route reaches it on (DAY.counter, shown on the chip only), so a password's chip
        # doesn't say "Day 1" on the drop day
        # drop day with Dunleavy already paid: the stamps (the radio back to Shoes) and Ruiz's marker (the radio to Ruiz) both
        # end in "bribed", so the milestone holds on either route (a shortcut holding the stamps made every Ruiz state look stuck)
        "dev_skip": [{"label": "Skip: drop day, Dunleavy paid", "effects": [
            *[ADD(i) for i in ("styrofoam_cup", "hook_line", "pencil_stub", "steel_mirror", "dummy_head", "sheet_strip")],
            *[SF(f) for f in ("met_preacher", "kite_received", "kite_read", "order_sent", "pencil_given", "radio_given", "bribed",
                              "knows_debt", "tray_kept", "thread_taken", "pawn_taken", "strip_taken", "hair_taken", "soap_taken", "mirror_taken",
                              "reply_read", "grille_known", "tunnels_known", "shakedown_done", "dummy_made")],
            SF("time", "morning"), SF("sched", "yard"), SF(DAY.counter, "3"), SF("went_out", "false"), SS("toilet", "dry"),
            *[HIDE(o) for o in ("toilet_paper_roll", "toothpaste_tube", "soap_on_dish", "shower_mirror")],
            VIEW("cell")]}, {"label": "Skip: plan sent", "effects": [
            *[ADD(i) for i in ("styrofoam_cup", "bent_spork", "fishing_line", "pencil_stub", "toilet_paper", "broken_radio", "toothpaste", "butter_foil")],
            *[SF(f) for f in ("met_preacher", "kite_received", "kite_read", "order_sent", "pencil_given", "radio_given", "tray_kept", "thread_taken", "pawn_taken",
                              "reply_read", "grille_known", "tunnels_known")],
            SF("time", "morning"), SF("sched", "showers"), SF(DAY.counter, "2"), SF("went_out", "false"), SS("toilet", "dry"), SS("tray", "eaten"), HIDE("tray"),
            *[HIDE(o) for o in ("toilet_paper_roll", "toothpaste_tube")],
            VIEW("cell")]}, {"label": "Skip: kite read", "effects": [
            *[ADD(i) for i in ("styrofoam_cup", "spork", "butter_foil", "fishing_line", "kite")],
            # grille_known and tunnels_known only ever turn true (they unlock the order's lines): set here to keep the proof in reach
            *[SF(f) for f in ("met_preacher", "kite_received", "kite_read", "tray_kept", "thread_taken", "pawn_taken", "grille_known", "tunnels_known")],
            SF("time", "morning"), SF("sched", "yard"), SF("went_out", "false"), SS("toilet", "dry"), SS("tray", "eaten"), HIDE("tray"),
            VIEW("cell")]},
            # the start itself, for the soft-lock proof: --from-dev-skip --dev-skip 3 --then '<the warned flags set>' lets the search
            # treat the four one-time warnings as already seen (they only print a line and set their own flag), which halves the states
            {"label": "Skip: none (the start, for proofs)", "effects": []},
            # the first day's first half, a milestone for the proof (the day loop makes start → kite read too big for one
            # search): breakfast kept, the bowl bailed, Preacher met on the pipe, still the first (yard-day) morning
            {"label": "Skip: met Preacher", "effects": [
            *[ADD(i) for i in ("styrofoam_cup", "spork", "butter_foil")],
            *[SF(f) for f in ("met_preacher", "tray_kept")],
            SF("time", "morning"), SF("sched", "yard"), SF("went_out", "false"), SS("toilet", "dry"), SS("tray", "eaten"), HIDE("tray"),
            VIEW("cell")]},
            # between plan sent and drop day, a milestone for the proof: lights out after the shower day, the radio fixed, the
            # dummy made and the mirror still down his jumpsuit (the shakedown comes at breakfast)
            {"label": "Skip: shower-day night", "effects": [
            *[ADD(i) for i in ("styrofoam_cup", "bent_spork", "fishing_line", "pencil_stub", "fixed_radio", "dummy_head", "steel_mirror")],
            *[SF(f) for f in ("met_preacher", "kite_received", "kite_read", "order_sent", "pencil_given", "radio_given", "tray_kept", "thread_taken", "pawn_taken",
                              "reply_read", "grille_known", "tunnels_known", "knows_debt", "soap_taken", "hair_taken", "mirror_taken", "dummy_made")],
            SF("time", "night"), SF("sched", "showers"), SF(DAY.counter, "2"), SF("went_out", "true"), SS("toilet", "dry"), SS("tray", "eaten"), HIDE("tray"),
            *[HIDE(o) for o in ("toilet_paper_roll", "toothpaste_tube", "soap_on_dish", "shower_mirror")], SHOW("mirror_gone"),
            VIEW("cell_night")]}],
        "passwords": __import__("passwords").PASSWORDS,   # a code at each milestone above, for players (scripts/passwords.py)
        "fallbacks": {
            "look": ["I give it a long look. It gives me nothing back. Fair trade."],
            "hand": ["I try it with both hands. Nothing moves but me.", "Nothing doing. It's as stuck as I am."],
            "talk": ["I talk to it. Sixty days of this and it'll start answering.", "I say something to it. The lights hum back. That's the whole conversation."],
            "move": ["Walk into that? I've had enough walls for one lifetime."],
            "combine": ["Those two? Not unless I want to look stupid with both.", "I try them together. Nothing. Wrong order, or wrong idea."],
            "use_item": _GENERAL_USE,
            "empty": {"look": ["Concrete. Painted, unpainted, peeling. It's all concrete in the end."], "hand": ["I grab a handful of air. Plenty of that. They ration everything else."], "talk": ["I say it to the empty air. Even the man next door coughs back, sometimes."], "move": ["Three steps that way and I'm at a wall. Three steps back. Repeat for sixty days."], "use_item": ["Nothing there to use it on."]},
            "self": {"look": ["Gus Mulvaney. Forty, broke, and doing twelve years for my kid brother's worst night."], "hand": ["I pinch myself. Still here."], "talk": ["\"You're going to get out of here, Gus.\" I almost believe me."], "use_item": ["I'd rather not."]},
        },
        "status_line": STATUS_LINE,   # what time it is, and the next goal (below the scenario's flags)
    },
    "character": {
        "name": "Gus",   # his own lines carry message.speaker "Gus"; his mouth never moves (no talk set: the owner, Dec 8 2026)
        "sprite_sets": {
            "idle": {"file": "sprites/gus_idle.png", "columns": 12, "rows": 3, "frame_rate": 2, "directions": ["down", "right", "up"]},
            "walk": {"file": "sprites/gus_walk.png", "columns": 6, "rows": 3, "frame_rate": 6.5, "directions": ["right", "down", "up"]},
        },
        "frame_width": 80, "frame_height": 124, "scale": 2.0, "walk_speed": 130,
        "shadow": {"width": 52, "height": 10, "opacity": 0.55, "offset_y": -2},
    },
    # No phase messages: a cycle's message replaces whatever line is showing (it wiped Gus's sock line in the
    # playthrough). The camera sprite turns on screen and its motor whirs (camera_servo) on every turn instead.
    "cycles": [{"id": "camera_sweep", "phases": [
        {"id": "away", "seconds": 8, "sound": "camera_servo"},
        {"id": "watching", "seconds": 6, "sound": "camera_servo"}], "views": ["yard"]}],
    "views": views,
    "flags": flags,
    "items": items,
    "combinations": combinations,
    "objects": objects,
    # The first morning, if he hasn't gone out yet: Dunleavy stops at the door and says the door is how you leave.
    # 70 s in, so a new player has time to look around and take the tray first; Shoes takes the tray when Dunleavy comes,
    # and if it was never taken he leaves the cup, spork and foil (the cup bails the bowl: the first puzzle)
    # (not while he's kneeling or lying down, nor during or just after Preacher's first pipe scene: on_the_pipe; a line
    # still being said finishes first: lines wait their turn)
    "events": [{"id": "yard_call", "one_shot": True, "trigger": ALL(
        {"type": "time_after", "seconds": 70}, {"type": "time_before", "seconds": 900}, INV("cell"), MORNING, YARD_DAY, NOT_OUT,
        {"type": "not_hiding"}, NF("on_the_pipe")),   # never during Preacher's first pipe scene, nor in the 20 s after it
        "effects": [IF([ST("tray", "full")], [SS("tray", "eaten"), HIDE("tray"), SOUND("slot_clank"),
                    # what the tray gives (its first Hand), so a player who looked around first loses nothing
                    IF([NF("tray_kept")], [ADD("styrofoam_cup"), ADD("spork"), ADD("butter_foil"), SF("tray_kept"),
                        M("Shoes slides the cup and spork back through the slot."),
                        M("\"Keep 'em, D-14. I order sporks by the thousand.\"", speaker="Shoes")])]),
                    HIDE("shoes_face"), SHOW("dunleavy_face"), SOUND("kroll_round"),
                    M("\"Yard's open, D-14. You get an hour outside today. Knock on the door if you want it.\"",   # "but only if you go now" cut from the take by its pauses (the panel's round 12)
                      speaker="Dunleavy"),
                    DELAY(5, [HIDE("dunleavy_face")])]}],
    # The opening: he lies on the bunk, staring at the light; he gets up during the second line (GETUP, below)
    # (lying there: the lights, then Danny; up off the bunk; then the room and breakfast through the slot. The cough
    # comes on its own, ten seconds later: see OPENING below)
    "phases": [{"id": "hole", "on_enter": [M(INTRO_LIGHTS), M(INTRO_DANNY), M(INTRO_DAY, sfx="slot_clank")]}],
    # Kroll walks the tier at night: be in the bunk (or leave the dummy there) when his light comes by (the bunk's first Hand)
    "patrols": [{
        "id": "kroll_round", "when": [NIGHT], "first_after": 30, "period": 75, "warn_seconds": 7, "notice_seconds": 1.5,
        "warn_sound": "kroll_round", "warn_cue": {"shake": 1, "color": [255, 228, 150]},
        "warn_message": KROLL_WARN, **({"warn_voice": VOICES[KROLL_WARN]} if KROLL_WARN in VOICES else {}),
        "sprite": sp("face_kroll_night", 5, 47, 8, 2),
        "stops": [{"views": ["cell_night"], "enter": 0, "leave": 6, "path": [list(SLIT_NIGHT), list(SLIT_NIGHT)], "safe_when": [ST("bunk", "dummy")]}],
        # the first time, he lets it go with a warning, so the rule is learnt before it kills (the fair-hunt rule)
        "on_caught": [IF([NF("kroll_grace")], [SF("kroll_grace"), SOUND("kroll_round"), {"type": "visual_cue", "cue": "red_pulse"},
            M("\"On your feet at two a.m., Mulvaney? In the bunk. Next time it's a write-up, and you won't like what's in it.\"",
              speaker="Kroll")], [DIE("Bed Check", "Sergeant Kroll's flashlight found you on your feet at two in the morning, and he wanted to know why. So did the warden. You can hear the count coming, footsteps and keys: be in your bunk, or leave someone there who looks like you.")])],
    }],
}


# ═════════════════════════════════════════════════════════════════════════
# 6. SOUND (scripts/make_audio.py makes every file; tools/chiptune.py renders the music from audio/songs/)
# ═════════════════════════════════════════════════════════════════════════
ROOM_SOUND = {   # view: (room bed, music)
    "cell": ("ambient_cell", "music_cell"), "cell_night": ("ambient_cell_night", "music_night"),
    "yard": ("ambient_yard", "music_yard"), "showers": ("ambient_showers", "music_showers"),
    "chow_hall": ("ambient_chow", "music_chow"), "chase_dark": ("ambient_chase", "music_escape"),
    "chase": ("ambient_chase", "music_escape"), "marsh": ("ambient_marsh", "music_dawn"),
}
FLOOR_STEPS = {"showers": "tile", "chase": "brick", "chase_dark": "brick"}   # everywhere else: sandals on concrete
def steps(kind):
    return {"sounds": [f"audio/steps/{kind}_{n}.mp3" for n in range(1, 5)], "volume": 0.5}
FLOORS = json.load(open(os.path.join(HERE, "floors.json")))   # build_floors.py: floors from the painted masks
for vid, wa in FLOORS.items():
    if vid in V:
        V[vid]["walk_area"]["floor"] = wa["floor"]
        if wa.get("blocked"):
            V[vid]["walk_area"]["blocked"] = wa["blocked"]
assert all(v["walk_area"]["floor"] for v in V.values() if "walk_area" in v), "a room has no floor in floors.json"
scenario["character"]["footsteps"] = steps("sandal")
for v in views:
    bed, music = ROOM_SOUND[v["id"]]
    v["ambient_audio"] = f"audio/{bed}.mp3"
    v["music"] = f"audio/{music}.mp3"
    if v["id"] in FLOOR_STEPS:
        v["walk_area"]["footsteps"] = steps(FLOOR_STEPS[v["id"]])
scenario["setting"]["music"] = "audio/music_cell.mp3"
scenario["setting"]["music_volume"] = 0.35
# silence where the room's own sound should carry it (round 17): Kroll's 2 a.m. round (his keys, boots and torch on
# the bed track), and the dark pipe chase until the penlight is on (just pipes and drips)
scenario["setting"]["music_variants"] = [
    {"when": [INV("cell_night"), KROLL_NEAR], "music": None},
    {"when": [INV("chase_dark")], "music": None},
]
scenario["setting"]["sounds"] = {
    "item_pickup": "audio/pickup.mp3", "combine": "audio/combine.mp3", "score": "audio/score.mp3", "death": "audio/death.mp3", "win": "audio/win_jingle.mp3",
    **{k: f"audio/{k}.mp3" for k in ("slot_clank", "door_slam", "pipe_knock", "flush", "cough_pipe", "saw_rasp", "drone_buzz",
                                      "camera_servo", "padlock_snap", "kroll_round", "door_clunk", "valve_roar",
                                      "radio_sax", "cuffs", "lighter", "paper_tear", "fence_rattle", "tray_clank", "siren_distant",
                                      "door_bang", "mirror_rattle", "cart_squeak", "steam_hiss")}}

# Effects are sfx= tags on the lines that make them. These sounds belong to a thing appearing instead:
# breakfast clanks through the slot whenever the tray comes back; the padlock snaps as the gate swings open.
cues = Cues()
cues.add(shows("tray"), "slot_clank")
cues.add(shows("gate_open"), "padlock_snap")
cues.apply(scenario)            # raises if a cue matched nothing; turns every sfx= tag into a play_sound

# The pixel picture: 480 x 270 game pixels, drawn with hard pixels at any window size (SCENARIO_SCHEMA → Pixel Art)
scenario["setting"]["pixel_art"] = {"width": 480, "height": 270}
# Hovering the cell door (or any way out) when it opens names where it leads; every new item flashes on the Items tab
scenario["setting"]["exit_hints"] = True
scenario["setting"]["item_tab_pulse"] = "every"

# Talking heads (build_people.py): whoever speaks is framed beside their words (Sierra style). Each line names its
# speaker (message.speaker: from the voice cues for a recorded line, stamp_speakers below; in the source for the rest)
# and the engine frames it with that speaker's portrait (setting.speakers; Kroll's night face after dark).
scenario["setting"]["speakers"] = {
    "Shoes": {"portrait": {"image": "portraits/shoes.png", "name": "Shoes"}},
    "Dunleavy": {"portrait": {"image": "portraits/dunleavy.png", "name": "Officer Dunleavy"}},
    "Kroll": {"portrait": {"image": "portraits/kroll.png", "name": "Sgt. Kroll"},
              "variants": [{"when": [NIGHT], "portrait": {"image": "portraits/kroll_night.png", "name": "Sgt. Kroll"}}]},
    "Preacher": {"portrait": {"image": "portraits/preacher.png", "name": "Preacher"}},
    "Ruiz": {"portrait": {"image": "portraits/ruiz.png", "name": "Ruiz"}},   # the owner's portrait (build_people.py)
}
# his own lines: said to the camera rather than with his back to us (the engine turns him; his mouth never moves)
scenario["character"]["talk_facing"] = "camera"

# Recorded lines: audio/voice/voices.json (exact line text -> clip, written by scripts/install_voice.py from
# scripts/voice_cues.json) puts `voice` on every message with that text. A reworded line simply goes unvoiced.
import json as _json
# advkit.voice.attach: messages, dialogue prompts (show_dialogue.voice), random_message lines (voices), hints and their
# nudges, end cards; then the combinations' own lines.
voicekit.attach(scenario, VOICES, keys=(("text", "voice"), ("nudge", "nudge_voice"), ("reason", "voice")))
for _c in scenario["combinations"]:
    if _c.get("message") in VOICES and "voice" not in _c:
        _c["voice"] = VOICES[_c["message"]]
# who speaks each recorded line, from the voice it was recorded in (scripts/voice_cues.json): Gus narrating is unnamed
with open(os.path.join(HERE, "voice_cues.json")) as _f:
    voicekit.stamp_speakers(scenario, _json.load(_f), names={"gus": None, "preacher": "Preacher", "preacher_yard": "Preacher",
                                                         "shoes": "Shoes", "dunleavy": "Dunleavy", "kroll": "Kroll",
                                                         "ruiz": "Ruiz", "tank": "Tank", "co": "CO", "narrator": None})
# One clip plays at a time (a new voice stops the last), so where one click says several voiced lines, they become one
# `sequence` (SCENARIO_SCHEMA → sequence): advkit.voice.chain_all, a pass over the whole file once every line has its
# voice. The first line runs in the first beat, and each later voiced line (with the sounds and unvoiced lines right
# after it) in a beat that waits for the line before it to finish (`after_voice`), so a re-recorded take re-times
# itself. Talk stays skippable (no lock_input; staged moments set it themselves, the owner, Dec 2026). in_view: leaving
# the room drops the words still to come; everything that changes the game (flags, items, states, a branch's deeds)
# runs in the first beat, so nothing is lost. A pause_before() line gets a real silence before it, with a sound in it (a
# cough); a pose held for the talk (kneeling at the pipe) ends after the last line. A deed may not change what a later
# line's branch reads: such a talk is written as two talks, one per branch, in its source.
GAP = 0.5   # breath between one speaker and the next
# One hero at a time: every pose names its sprite as the hiding one_hero_pose (one_hero_pose() and hero_pose() above); nothing may slip back
assert not bare_poses(scenario, "gus_"), f"a pose shown after a bare start_hiding: {bare_poses(scenario, 'gus_')}"
_OPENING = scenario["phases"][0]["on_enter"]
scenario["phases"][0]["on_enter"] = []   # the opening is staged by hand below
voicekit.chain_all(scenario, gap=GAP)
assert not voicekit.unmarked(scenario), f"pause_before() on a line that isn't voiced: {voicekit.unmarked(scenario)}"
# OPENING: he lies on the bunk staring at the light (the lying pose; start_hiding's object and at) through the first
# two lines, gets up off it and walks to the middle as the third starts, and ten seconds after it a cough comes
# through the wall, on its own. One sequence, each beat waiting for the line before it (no clip lengths in here).
# (only if he's still lying there: a click to walk gets him up sooner, and then this does nothing)
# getting up goes through the bunk poses (BED_UP), he stands a moment where he sat, then walks off
# he turns to us at the end of the walk: the third line has started by then, and his talking frames face the camera
GETUP = get_up([{"type": "traverse", "path": [[BED_SPOT["x"], BED_SPOT["y"]], [430, 662], [510, 660]], "seconds": 1.5,
                 "sprite_set": "walk", "facing": "right", "then": [{"type": "set_character", "facing": "down"}]}])
_cough = M(INTRO_COUGH)
if INTRO_COUGH in VOICES: _cough["voice"] = VOICES[INTRO_COUGH]
_lights, _danny, *_day = _OPENING
assert _lights["text"] == INTRO_LIGHTS and _danny["text"] == INTRO_DANNY and _day[0]["text"] == INTRO_DAY
# all three opening lines lock input, from the first moment of the wake (the picture fades up under the first line),
# so an early click can't put a room description ahead of the opening (the panel's round 8)
for _m in (_lights, _day[0]): _m["lock_input"] = True
scenario["phases"][0]["on_enter"] = [SEQ(
    BEAT_(LIE),
    BEAT_(_lights, wait=WAKE_HOLD),                  # as the wake starts to fade the room up, after the music's beat alone
    # (Danny's line is no longer here: it is said to Preacher, "What are you in for?", where his answer pays it off;
    # the round 16 panel heard it twice in ten minutes)
    BEAT_(GETUP, after_voice=True, wait=GAP),        # up off the bunk as the third line comes
    BEAT_(_day, wait=0.4),
    BEAT_(IF([INV("cell")], [_cough]), after_voice=True, wait=10))]
scenario["metadata"]["credits"] += (" Voices: Gus by ElevenLabs' Jerry B., Preacher by ElevenLabs' Brother Wayne Hudson,"
                                    " Dunleavy by Rory - New England Male, Kroll by Admiral Action - Military Man, Shoes by Nate,"
                                    " Ruiz by Virgo - Calm, Tank by Coby, the CO by Jim Coppertree, the death cards by"
                                    " Robert - Measured Thriller Narrator (Eleven v4, ElevenLabs paid plan).")

# Every conditional hint has a vague first press (H's nudge=, at the hint itself): checked here, nothing patched
for v in views:
    for h in v["hints"]:
        assert not h.get("when") or h.get("nudge"), f"{v['id']}: hint without a vague first press: {h['text'][:60]}"


def _scores(node, out):
    if isinstance(node, dict):
        if node.get("type") == "add_score":
            out[node["id"]] = node["points"]
        for v in node.values():
            _scores(v, out)
    elif isinstance(node, list):
        for v in node:
            _scores(v, out)
    return out
_total = sum(_scores(scenario, {}).values())
assert scenario["setting"]["max_score"] == _total, f"max_score {scenario['setting']['max_score']} != the points on offer, {_total}"
# People answer what's held up to them in their own voice (object fallbacks: an item nobody wrote a line for)
_KROLL = {"use_item": ["Kroll looks at what's in my hand. \"Put that away before I make it evidence, Mulvaney.\""],
          "hand": ["I keep my hands where Kroll can see them. It's the only thing he likes about me."]}
_DUNLEAVY = {"use_item": ["Dunleavy glances at my hand and back at his phone. \"That's not money, Mulvaney.\""],
             "hand": ["Dunleavy steps back. \"Hands to yourself. I've got enough problems.\""]}
_SHOES = {"use_item": ["Shoes squints at it. \"Can't eat it, can't play it. Keep it, D-14.\""]}
_PREACHER = {"use_item": ["\"I've had thirty-one years to want things. That ain't one of them.\""]}
_TANK = {"use_item": ["Tank chews, swallows, and lets it go by without comment."]}
_RUIZ = {"use_item": ["Ruiz glances at what I'm holding and goes back to his notebook. \"That is not music, D-14.\""]}
_CO = {"use_item": ["The CO taps his wand on his palm. \"Whatever that is, it goes back to your cell with you.\""]}
PEOPLE_FALLBACKS = {
    **{o: _KROLL for o in ("kroll_body", "kroll_face", "kroll_day_face", "shower_kroll")},
    **{o: _DUNLEAVY for o in ("dunleavy_body", "dunleavy_face", "dunleavy_waiting", "dunleavy_waiting_body", "dunleavy_smoke", "shower_dunleavy")},
    **{o: _SHOES for o in ("shoes_face", "shoes_body", "chow_shoes")},
    "preacher_yard": _PREACHER,
    # the pipe is Preacher's phone, but the bowl is a bowl: Gus's own line, whatever the water's doing
    "toilet": {"use_item": ["Drop that down the bowl? This plumbing keeps everything. Including grudges."]},
    **{o: _TANK for o in ("tank", "tank_stand", "tank_legs")},
    **{o: _RUIZ for o in ("ruiz", "ruiz_legs")},
    "chow_guard": _CO,
    # Preacher's work and his wall
    "chess_set": {"use_item": ["On Preacher's board? He'd call it cheating. He'd be right."]},
    "left_wall": {"use_item": ["I tap the wall with it. Preacher taps back. Neither of us knows what it means."]},
}
for _o in objects:
    if _o["id"] in PEOPLE_FALLBACKS and "fallbacks" not in _o:
        _o["fallbacks"] = kit.fallback_pools(copy.deepcopy(PEOPLE_FALLBACKS[_o["id"]]), where=_o["id"])
assert {o["id"] for o in objects} >= set(PEOPLE_FALLBACKS), set(PEOPLE_FALLBACKS) - {o["id"] for o in objects}

# the hero speaks without a frame by design (the player is looking at him)
scenario["metadata"].setdefault("lint", {}).setdefault("no_portrait", ["Gus"])
scenario["metadata"]["lint"]["no_portrait"] += ["CO"]   # a voice past the detector, never framed
scenario["metadata"]["lint"]["hero_talk"] = "owner: no mouth movement, Gus faces camera (Dec 8 2026)"
# stand spots that are right as they are: at the toilet he stands in front of the wall, so at night he covers the hole
# he cut behind the bowl (it is in the wall behind him, not under his feet)
# lying, kneeling and sawing poses are shorter than the standing hero by design, each frame cropped to the figure
scenario["metadata"]["lint"]["pose_fit"] = {
    "gus_lie_back": "lying on the bunk: shorter by design; anchored on the bunk, where he lies, not where he stands to get in",
    "gus_bunk_elbow": "propped on an elbow in the bunk: shorter by design",
    "gus_saw": "kneeling at the grille with the blade: shorter by design",
    "gus_kneel_talk": "kneeling at the bowl: shorter by design",
    "gus_kneel_bail": "kneeling at the bowl: shorter by design",
}
# Validator warnings known and accepted, by class and count, each with its reason (tools/lint/accept.mjs): `make.py
# check --strict` fails on any other class, on a count that rose, and on an entry no warning matches any more
scenario["metadata"]["lint"]["accept"] = {
    "portraits": {"count": 1, "why": "owner ask: Tank's portrait"},
    "item-coverage": {"count": 10, "why": "every person answers any item in his own voice (fallbacks.use_item), but without {item}: the engine lower-cases item names ('letter to danny'), so the lint, which counts only {item} lines, reads them as the generic fallback (shared request: count an object's own use_item pool)"},
    "locale": {"count": 5, "why": "voiced lines that say 'aluminium', 'jewellery' and 'maths' the British way: respelling them would not match the take (owner's voice batch 6)"},
}
# one spelling: American, the setting's (tools/lint/locale.mjs)
scenario["metadata"]["lint"]["locale"] = "en-US"
# phrases quoted on purpose: the two verses and the kite's words, read again where the player counts them
# and four sentences said word for word in two voiced lines each: their words can't change without losing the take, so
# they wait for the next voice batch (the owner's voice ask on the dashboard), then come off this list
scenario["metadata"]["lint"]["repetition"] = {"allow": ["And God said, Let there be light", "Our soul is escaped as a bird", "when the watcher looks away",
                                                        "A black square into the crawlspace", "across the hair from the drain", "It needs something to bind it",
                                                        "Pipes ticking, the tier breathing, keys somewhere far off"]}
# lines that say a thing reacts where nothing is drawn (tools/lint/reactions.mjs), right as they are
scenario["metadata"]["lint"]["reactions"] = {
    "treeline": "the butter foil 'winks at the sun' in Gus's own hand: the item glinting, not the pines reacting",
    "yard_camera": "the same foil line; the camera's own whir plays camera_servo",
    "shower_fan": "the fan hums all the time: its blades turn on screen and its hum is in the showers' room bed",
}
scenario["metadata"]["lint"]["stand_spot"] = {
    "toilet": "in front of the bowl; the cut grille hole is in the wall behind him",
    "toothpaste_tube": "at the sink beside the bowl; the cut grille hole is in the wall behind him",
    "shower_head": "under the shower: the drip falls from the head to the wall's foot behind him, as a shower's should",
}
# the card's voiced lines, counted from the scenario itself (advkit.voice's lines, as `voice.py --report` reads them):
# the distinct lines with a take, so the card can't go stale when lines are voiced or reworded (it said 579 from
# voices.json, which counts takes, not lines in the game)
_voiced = {_n.get(_t) for _t, _k, _n in voicekit._lines(scenario, []) if _n.get(_k)}
# and the voiced places a line is said, as `voice.py --report`'s "lines voiced" counts them (the same words said at
# two objects count twice there). The card gives both, so a reader who runs the report gets the same numbers. (The
# report's per-room "unique" sum is neither: cell and cell_night share their objects, so it counts those twice.)
_voiced_all = sum(1 for _t, _k, _n in voicekit._lines(scenario, []) if _n.get(_k))
# ways to die = the distinct death cards (a lose card's title), points = setting.max_score: counted, never typed
_deaths = set()
def _find_deaths(node):
    if isinstance(node, dict):
        if node.get("type") == "game_over" and node.get("result") == "lose":
            _deaths.add(node.get("title") or node.get("reason"))
        for _v in node.values():
            _find_deaths(_v)
    elif isinstance(node, list):
        for _v in node:
            _find_deaths(_v)
_find_deaths(scenario)
# the headline is `voice.py --report`'s own game-wide count (coverage_total: each line once, though cell and
# cell_night share objects), so a reader who runs the report lands on the card's numbers exactly
_cov_voiced, _cov_total = voicekit.coverage_total(scenario)
_all_lines = sum(1 for _t, _k, _n in voicekit._lines(scenario, []))
_counted = {"VOICED": f"{_cov_voiced:,}", "VOICED_LABEL": f"of {_cov_total:,} different lines voiced ({_voiced_all:,} of {_all_lines:,} counting repeats)", "DEATHS": str(len(_deaths)), "MAX_SCORE": str(scenario["setting"]["max_score"])}
for _st in scenario["metadata"]["made_stats"]:
    _st["n"], _st["label"] = _counted.get(_st["n"], _st["n"]), _counted.get(_st["label"], _st["label"])
write_json(scenario, OUT)
print("objects", len(objects), "items", len(items), "views", len(views))
