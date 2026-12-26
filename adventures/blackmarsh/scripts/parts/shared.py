"""Moments several rooms share: the morning wake, the bunk (in and out of it, pose by pose), lights out, Gus at the door
window, the bribe, Kroll's torch, the walk-outs, and view() (every room's view is made with it).

Part of Blackmarsh's generator (scripts/build_adventure.py runs the parts in order). Edit here, never adventure.json."""
from ._kit import *  # noqa: F401,F403  (everything the parts before this one define)

# ═════════════════════════════════════════════════════════════════════════
# 1. SHARED MOMENTS
# ═════════════════════════════════════════════════════════════════════════
# ── the day loop: morning (yard or showers), evening (chow, once step-down is approved), night ──
def CAUGHT(die, *steps, facing=None):
    """play_pose: `steps` (STEP_), then the card `die`; he is held on his last frame under it."""
    d = {"type": "play_pose", "steps": list(steps), "then": [die]}
    if facing:
        d["facing"] = facing
    return d

# ── taking a thing: his own take sets (build_take.py), placed from the hand point measured on each sheet ──
from advkit import anchors as _anchors  # noqa: E402
_TAKE_SHEETS = {"take_up": ("gus_take_up", False), "take": ("gus_take", True)}   # set: sheet, low hand
_SPRITES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "sprites")


def _frame(sheet):
    """A sheet's frame size, from its sidecar (advkit.sprites.save_sheet)."""
    with open(os.path.join(_SPRITES, f"{sheet}.json")) as f:
        d = json.load(f)
    return d["frame_width"], d["frame_height"]


TAKE_OFFSET = {}
for _set, (_sheet, _low) in _TAKE_SHEETS.items():
    _fw, _fh = _frame(_sheet)
    _pt = _anchors.hand_point(os.path.join(_SPRITES, f"{_sheet}.png"), _fw, _fh, frame=(0, 0), toward="right", low=_low)
    TAKE_OFFSET[_set] = _anchors.grab_offset(_pt, _fw, _fh)


def _fist_up():
    """take_up's closed fist (frame 1): the rightmost pixel of the raised arm above his shoulders, a pixel and a half
    back (hand_point's highest pixel on that frame is his head). The thing is placed in the fist, not the open hand
    (the independent panel's round 24: the toilet paper and toothpaste were taken 20-25 px under the hand that took
    them, since the hand closes a step lower than it opened)."""
    import numpy as _np
    from PIL import Image as _Image
    fw, _ = _frame("gus_take_up")
    a = _np.asarray(_Image.open(os.path.join(_SPRITES, "gus_take_up.png")).convert("RGBA"))[:, fw:2 * fw, 3] > 40
    top = next(y for y in range(a.shape[0]) if a[y].any())
    head = max(_np.nonzero(a[y])[0].max() for y in range(top, top + 3))       # his crown's right edge (his fist is 4 rows below it)
    fist = [y for y in range(top, top + 30) if _np.nonzero(a[y])[0].max() > head + 8][:8]   # the fist, right of it
    x = float(_np.median([_np.nonzero(a[y])[0].max() for y in fist])) - 3.0
    return (x + 0.5, float(sum(fist) / len(fist)) + 0.5)


TAKE_OFFSET["take_spork"] = TAKE_OFFSET["take"]   # the same reach with the spork in the hand
TAKE_OFFSET["take_up_fist"] = _anchors.grab_offset(_fist_up(), *_frame("gus_take_up"))
# the crouch over a drain (build_deeds.py gus_crouch_down, drawn facing right): his hands between his knees, as drawn
CROUCH_HAND = (58.0, 100.0)
TAKE_OFFSET["crouch_down"] = _anchors.grab_offset(CROUCH_HAND, *_frame("gus_crouch_down"))
# the padlock sawn with his back to us (build_deeds.py gus_saw_up): take_up's closed fist, the blade across it
TAKE_OFFSET["saw_up"] = TAKE_OFFSET["take_up_fist"]
# at floor level (build_floor.py, polish round 5): the open hand's fingertips on the floor (crouch_reach frame 0: the
# drain's grate), the form's front edge under the palm (crouch_slide frame 0: the door's foot)
for _set in ("crouch_reach", "crouch_slide"):
    _fw, _fh = _frame(f"gus_{_set}")
    TAKE_OFFSET[_set] = _anchors.grab_offset(_anchors.hand_point(os.path.join(_SPRITES, f"gus_{_set}.png"), _fw, _fh,
                                                                 frame=(0, 0), toward="right", low=True), _fw, _fh)
RISE = RISE_POSE["steps"][0]   # halfway up from a squat or a kneel (build_floor.py): never a pop to standing


def take_spot(set_, grab, facing):
    """Where he stands (x, y, facing) so the hand of `set_` lands on `grab` (the thing's middle, 960x720): `take_up`
    from behind (facing up) with the open hand on it (a thing that drops into his hand), `take_up_fist` with the
    closed fist on it (a thing he picks off a shelf: the fist is where it is taken), `take` side-on for a bunk or a
    table (facing left mirrors it), `crouch_down` for the floor, `saw_up` for the padlock."""
    x, y = _anchors.reach_spot(grab, TAKE_OFFSET[set_], facing)
    # never off the floor's foot (every room's floor ends at y 719): since his second drawing (20% taller, Dec 22 2026)
    # a thing at a short man's hand height (the bunk's blanket, the table's spoon, the shower mirror, the chain's
    # foot) would put his feet below the frame; there his hand meets it a little above the point, on the thing still
    return (x, min(y, FLOOR_FOOT), facing)


FLOOR_FOOT = 714


def TAKE(set_, facing, *deed, times=1, sound=None, then=()):
    """The reach: his hand out to it, open (frame 0), then closed on it (frame 1, half a second in), where `deed` (the
    item, the thing hidden, its flag) lands; he is drawn standing where take_spot() put him. `times` > 1 repeats the
    reach first (a screw turned twice, a chain hauled), the deed on the last; `sound` plays as the last one shows.
    `then`: what follows the pose (his line about it: said after the reach, turned to us, never with his back to us
    while his hand is up at a shelf or a wall: the independent panel's round 25, Ground Rule 27)."""
    last = {"sprite_set": set_, "seconds": 1.1, "effects": list(deed), "at_frame": 1}
    if sound:
        last["sound"] = sound
    if not deed:
        del last["effects"], last["at_frame"]
    pose = {"type": "play_pose", "facing": facing,
            "steps": [{"sprite_set": set_, "seconds": 1.1} for _ in range(times - 1)] + [last]}
    if then:
        pose["then"] = list(then)
    return pose


ADV_ROOT = os.path.join(HERE, "..")   # the adventure folder (voice clips are read from it)


def reaches_for(line, most=7):
    """How many 1.1 s reaches cover `line` (its recorded clip, else its reading time), at least one."""
    return max(1, min(most, round((voicekit.say_seconds(line, VOICES, ADV_ROOT) - 0.6) / 1.1)))


def TAKE_SAID(line, set_, facing, *deed, sound=None, spot=None):
    """His line said WHILE his hands do it (the independent Polish Lead's round 3: "the drain hair peeled", "the spork
    bent under the bunk lip", "the strip torn", "the dummy tucked in" each played one 1.1 s reach and then the rest of
    the line over him standing idle): [M(line), a play_pose of `set_` reaches for about as long as the line, the deed
    (`deed`, `sound`) on the closed frame of the middle reach, then he turns to us]. Only for sets drawn side-on with a
    drawn mouth (take, crouch_down: build_gus_talk.py SETS), so his mouth moves on it; a set drawn from behind keeps
    TAKE's `then` (the line after the reach, turned to us). `spot`: walk there first (take_spot's), the line and the
    work starting as he arrives."""
    if spot:   # he faces the way the spot was worked out for (polish round 4: the bunk's spork bend stood him at the
        facing = spot[2]   # bunk's foot facing right, away from it, his hand in the air: bend_spork's default facing)
    n = reaches_for(line)
    steps = [{"sprite_set": set_, "seconds": 1.1} for _ in range(n)]
    mid = steps[(n - 1) // 2]
    if deed:
        mid.update(effects=list(deed), at_frame=1)
    if sound:
        mid["sound"] = sound
    work = [M(line), {"type": "play_pose", "facing": facing, "steps": steps, "then": [dict(FACE_US)]}]
    if spot:
        return [{"type": "traverse", "from_here": True, "path": [list(spot[:2])], "sprite_set": "walk",
                 "facing": spot[2], "then": work}]
    return work


def FLOOR_SAID(line, set_, facing, *deed, spot=None, seconds=None, sound=None):
    """His line said while he squats at the floor (polish round 5: the drain's hair and the form under the door were a
    hands-on-knees crouch with nothing seen): `set_` (crouch_reach: the hand down, then up with the thing; crouch_slide:
    the form slid, then the empty hand) held for the line, the deed on its second frame, then halfway up (RISE) and
    turned to us. `spot`: take_spot's, walked to first."""
    st = {"sprite_set": set_, "seconds": seconds or round(max(1.6, voicekit.say_seconds(line, VOICES, ADV_ROOT) - 0.4), 1)}
    if deed:
        st.update(effects=list(deed), at_frame=1)
    if sound:
        st["sound"] = sound
    work = [M(line), {"type": "play_pose", "facing": facing, "steps": [st, dict(RISE)], "then": [dict(FACE_US)]}]
    if spot:
        return [{"type": "traverse", "from_here": True, "path": [list(spot[:2])], "sprite_set": "walk",
                 "facing": spot[2], "then": work}]
    return work


def KNOCK(facing, sound, *deed, times=2, set_="take", then=()):
    """His fist to a door or a wall, `times` raps, the sound on each (a take set's reach, a beat apiece); `then`: his
    line after it, turned to us (a knock from behind keeps his face away while it plays)."""
    steps = [{"sprite_set": set_, "seconds": 0.6, "sound": sound} for _ in range(times)]
    if deed:
        steps[-1].update(effects=list(deed), at_frame=1)
    pose = {"type": "play_pose", "facing": facing, "steps": steps}
    if then:
        pose["then"] = list(then)
    return pose


def REACH(spot, set_, *deed, times=1, sound=None, then=()):
    """Walk to `spot` (take_spot's), then TAKE there: a deed done at a place the thing's own walk_to doesn't stand him
    (the bunk's walk_to is for lying down). `then`: TAKE's (his line, after the reach)."""
    return {"type": "traverse", "from_here": True, "path": [list(spot[:2])], "sprite_set": "walk", "facing": spot[2],
            "then": [TAKE(set_, spot[2], *deed, times=times, sound=sound, then=then)]}


def POSE_AT(obj_id, seconds, at_frame, *deed, sound=None, then=()):
    """A pose object of his in its own place (the bowl, the grille: build_deeds.py), the deed on `at_frame`; `then`:
    what follows it (his line, turned to us, for a pose drawn with his back to us)."""
    st = {"object": obj_id, "seconds": seconds, "effects": list(deed), "at_frame": at_frame}
    if sound:
        st["sound"] = sound
    pose = {"type": "play_pose", "steps": [st]}
    if then:
        pose["then"] = list(then)
    return pose


def STEP_(seconds, *effects, sound=None, obj=None, set_="idle"):
    """One beat of CAUGHT: one of his sets where he stands (idle; `surrender`: hands up, held under the card;
    `caught`: hands up, then cuffed; `collapse`: knees buckling, then flat; `flat`: held down; build_caught.py), or the pose object `obj` in his place, for `seconds`,
    with `sound` and `effects` as it shows."""
    st = {"object": obj} if obj else {"sprite_set": set_}
    st["seconds"] = seconds
    if sound:
        st["sound"] = sound
    if effects:
        st["effects"] = list(effects)
    return st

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
# The bunk poses are Gemini edits of the bunk painting, cut out by build_bed_poses.py, which lists them in
# sprites/bed_poses.json (a pose not listed is skipped). Redrawn with Gus's second drawing (Dec 22 2026, 20% bigger):
# lying, elbow, legs over the edge, sitting, pushing up, nearly up (the hips-lifting step dropped: push → rise reads).
_BED = json.load(open(os.path.join(HERE, "..", "sprites", "bed_poses.json"))) if have("sprites/bed_poses.json") else {}
BED_LIE, BED_SIT = _BED.get("gus_lie_back"), _BED.get("gus_sit_edge")   # lying and sitting: their own objects (art.py)
BED_POSES = {k: v for k, v in _BED.items() if k not in ("gus_lie_back", "gus_sit_edge")}   # the in-betweens
# (pose, seconds it is held, sound as it starts). Getting up, in order; lying down plays the same poses backwards
# with its own timings. A sound whose pose is skipped moves on to the next pose that shows (or the end). Silent by the
# owner's call (Dec 5 2026: the stand-in creaks "didn't sound right"); only the room's bed plays under it.
BED_UP = [("gus_bunk_elbow", 0.5, None),           # up on one elbow
          ("gus_bunk_swing", 0.45, None),          # legs swing off the edge
          ("gus_sit_edge", 1.4, None),             # sits on the edge a moment: tired, in a cell, nowhere to be
          ("gus_bunk_push", 0.45, None),           # leans forward and pushes up off the mattress
          ("gus_bunk_rise", 0.35, None)]           # nearly up
BED_DOWN = [("gus_bunk_rise", 0.35, None), ("gus_bunk_push", 0.4, None),
            ("gus_sit_edge", 1.2, None),            # the weight going down onto a two-inch mattress on steel
            ("gus_bunk_swing", 0.4, None), ("gus_bunk_elbow", 0.45, None)]
STAND_HOLD = 0.6        # standing where he sat, facing us, before he walks off (no pop from sitting into a stride)
def _bed_steps(steps):
    """The declared steps whose pose exists (gus_sit_edge always does; the others are listed in bed_poses.json)."""
    return [(pose_id, secs, sound) for pose_id, secs, sound in steps if pose_id == "gus_sit_edge" or pose_id in BED_POSES]
def bunk_moves(steps, pose_id=None, then=()):
    """Through the bunk poses `steps` in his place, then `pose_id` (None: none, he stands), then `then`, only while he
    is still in them (a click to walk gets him up and drops the rest): advkit's lie_down, a start_hiding with
    `steps` and `then` (ADVENTURE_SCHEMA → Getting into and out of a hiding pose), standing at BED_SPOT."""
    return kit.lie_down(pose_id, _bed_steps(steps), then=then, at=BED_SPOT)
# A click to walk while he lies there (or sits, mid-way up or down) gets him up first: each bunk pose declares the rest
# of BED_UP from where it is as its exit_steps (ADVENTURE_SCHEMA → Getting out of a hiding pose), the engine shows them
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
_SHAKEDOWN_CUFFS = CAUGHT(SHAKEDOWN_DEATH, STEP_(1.6, sound="cuffs", set_="surrender"))
WAKE = DAY.sleep(   # morning, the daily flags put back, the other day's schedule; then the cell's own morning
    IF([ST("vent_grille", "open")], [SS("vent_grille", "cut"), HIDE("grille_hole")]),
    SS("tray", "full"), SHOW("tray"), SHOW("shoes_face"), SF("ate_chow", "false"),
    SF("heard_sleep_tight"),   # Kroll's "Sleep tight" at the door is the first lights out's only (LIGHTS_OUT)
    VIEW("cell"),
    # caught with the mirror on him: the shakedown comes first, one line, and the death card follows straight on
    IF([F("mirror_taken"), NF("shakedown_done"), HAS("steel_mirror")],
       [M("Six a.m., and the door bangs open before breakfast: shakedown. Kroll goes through the bunk, then through me."),
        # he is still lying in the bunk, where a pose on him isn't drawn, and fall_asleep lays him down again just
        # after this (LIE): a beat later Kroll has him on his feet (a played get-up could be walked out of, and the
        # card must come); the morning's get-up then finds him standing and does nothing
        DELAY(0.3, [dict(STOP_HIDING), _SHAKEDOWN_CUFFS])],
       _MORNING_LINES),
)
# When the morning is over the tray has gone back and the slip's news is old, whatever he did: the flags that only
# matter in the morning are put back, so a day's leftovers never split the rest of it in two (the soft-lock proof
# counts every combination of flags; this halves it more than once). ate_chow likewise only matters in the evening,
# and at lights out the door is done for the day whether he went out or not (went_out).
SLEEP_TIGHT = "\"Sleep tight, Mulvaney.\""   # Kroll's words: the first lights out, the torch on the dummy (one clip); Gus pictures them at the gate
MORNING_OVER = [SS("tray", "eaten"), SF("slip_day", "old"), SF("shoes_paying", "false")]
LIGHTS_LINE = "Lights out. The bulb dies with a tick, and the floodlight outside draws one cold stripe across the floor."
SHAKEDOWN_WHISPER = "Then a whisper, passed cell to cell down the tier: \"Shakedown at breakfast. Kroll's looking for a mirror.\" Whatever I've got, it had better not be on me."
# The middle nights each get one thing shown (the panel's round 21: days 2 and 3 run on the same loop): the second night
# Kroll's keys stop at the door and his face fills the window while Gus lies still (kroll_paused, a first-time flag the
# proof folds); the night before the shakedown the whisper comes knocking down the pipes, the camera on the door.
KROLL_PAUSE = "Keys, then boots, and they stop at my door. A long look through the glass at a man lying very still. Then the keys walk on."
DOOR_GLASS = (832, 290)   # the door window (the faces at SLIT_NIGHT), for a push in
# polish round 3: at 1.5 the camera's clamp shows x 320-960, which cut his head on the pillow at the frame's left edge;
# at 1.75 the frame starts at x 411, clear of the bunk's head, so the push is the door alone
GLASS_ZOOM = 1.75
DOOR_SLOT = (830, 385)    # the night door's food slot (kroll_slot, 367-405), for a push in
# Round 29 (the independent panel's round 28: at 2x the camera's clamp left the slot at the frame's right edge, its face
# about 110x90 px): at 3x the clamp lets the camera centre within 30 game units of the slot, and the face (read at twice
# the density) fills about a sixth of the frame. A whole number, so the pixel-art camera stays on the grid.
SLOT_ZOOM = 3
CENTRE = (480, 360)
LIGHTS_OUT = [
    *DAY.to("night"), SF("went_out", "true"), HIDE("tray"), HIDE("shoes_face"), *MORNING_OVER, SF("ate_chow", "false"),
    VIEW("cell_night"), LIE,   # the room comes up with him already lying there
    # the night before the shakedown (never the first night: the mirror comes from the showers, day 2 at the earliest)
    IF([F("mirror_taken"), NF("shakedown_done")], [SEQ(
        BEAT(M(LIGHTS_LINE)),
        after_said(LIGHTS_LINE, zoom_on(DOOR_GLASS, GLASS_ZOOM, 1.2), M(SHAKEDOWN_WHISPER, sfx="pipe_knock"), gap=0.6),
        BEAT(zoom_on(CENTRE, 1, 1.2), after_voice=True, wait=0.6), in_view=False)],
    # the first night, Kroll passes the door with the words he says at the end (the motif: the torch on the bunk, the
    # gate) (the flag is set at the next wake, WAKE: a deed beside the line would run before the talk reads it).
    # heard_sleep_tight is only ever read as "not yet" (here and nowhere else), so the proof retires it once it is set
    [IF([NF("heard_sleep_tight")], [M(LIGHTS_LINE), M(SLEEP_TIGHT, sfx="kroll_round", speaker="Kroll")],
        # the second night: he stops and looks (his face goes again in the last beat, wherever Gus is by then)
        [IF([NF("kroll_paused")], [SF("kroll_paused"), SEQ(
            BEAT(M(LIGHTS_LINE)),
            after_said(LIGHTS_LINE, SOUND("kroll_round"), SHOW("kroll_face"), M(KROLL_PAUSE), gap=1.0),
            BEAT(HIDE("kroll_face"), after_voice=True, wait=0.8), in_view=False)],
            [M(LIGHTS_LINE)])])]),
]

# A night slept through from the bunk: the evening is over as at lights out, but no night room, no lines; WAKE follows
NIGHT_PASSES = [*DAY.to("night"), SF("went_out", "true"), HIDE("tray"), HIDE("shoes_face"), *MORNING_OVER, SF("ate_chow", "false")]

# Going to sleep: he lies down with his eyes open, shuts them a second later, the picture fades to black, the next
# part of the day happens in the dark, and the picture comes back with him still lying there; his eyes open after.
# (gus_lie_back's second frame is his eyes shut, picked by the eyes_shut flag: frame_when)
BEAT_ = kit.BEAT   # a sequence beat (advkit); pause_before() below marks a live-dialogue pause on a line
pause_before = voicekit.beat   # live dialogue: a real pause before this (voiced) line, with a sound in it (a cough down the pipe)
FADE = {"type": "visual_cue", "cue": "fade_to_black", "seconds": 1.5, "hold": 1.0, "fade_back": 1.5}
def fall_asleep(then, lying=False, morning=False, wake=()):
    """Lie down (unless he is already lying there: `lying`), shut his eyes, fade, then `then`: timed from the moment
    he is lying (lie_down's `then`), so the bunk poses' seconds can change freely. `morning`: once his eyes open he
    gets up (the panel's round 17: lying flat, he took the pencil and the radio through a slot across the cell). `wake`:
    effects once his eyes open (the first chow takes him from the bunk)."""
    awake = [SF("eyes_shut", "false"), *(get_up() if morning else []), *wake]
    asleep = [DELAY(1.2, [SF("eyes_shut")]), DELAY(2.0, [FADE]), DELAY(3.6, [*then, LIE, DELAY(2.5, awake)])]
    return [SF("eyes_shut", "false"), *(asleep if lying else lie_in_bunk(asleep))]
# A step-down request written this morning is approved by the evening (owner, Dec 17 2026: once he has asked, they come
# for him the same day if it is early enough, else the next): a request still pending as the evening comes can only
# have been written today (one written in the evening or the night is approved at the next wake, _morning_lines).
# slip_day "new" in the evening: the slip comes with Dunleavy at the slot (forced_chow says it).
SAME_DAY_SLIP = IF([F("chow_privilege", "pending")], [SF("chow_privilege", "true"), SF("slip_day", "new")])
TO_EVENING = [*DAY.to("evening"), SF("went_out", "true"), HIDE("tray"), HIDE("shoes_face"), *MORNING_OVER, SAME_DAY_SLIP]
# The neighbour's cough (owner, Dec 17 2026: in the opening it came ten seconds after breakfast and landed on Shoes's
# first answer at the slot). Now it comes once, as he is walked back into the cell after his first hour out: evenings
# only (Shoes works the slot in the mornings), never on the evening Dunleavy comes for the first chow, and as the last
# effect of the walk back, so no dialogue is open. Before he has met Preacher it is the line (a clue to knock); after,
# only the cough through the wall a moment later.
NO_CHOW_DUE = [ANY(NF("chow_privilege"), NF("chow_left", "3"), F("ate_chow"))]
BACK_IN = [IF([NF("cough_heard"), *NO_CHOW_DUE], [SF("cough_heard"), IF([NF("met_preacher")], [M(INTRO_COUGH)], [DELAY(3, [SOUND("cough_pipe")])])])]
DOOR = {"sound": "door_clunk"}    # set_view through the cell door, either way: it clunks
def walk_out(then):
    """He walks to the door from wherever he stands (traverse from_here: the floor's own path at his walk pace, no walk
    at all if he's already there, and the walk frames stop the moment he arrives), then `then` (the room change).
    Owner, Dec 5 2026: the walk-out "never stops if I'm already on the right side of the room"."""
    walk = {"type": "traverse", "from_here": True, "path": [list(AT_DOOR[:2])], "sprite_set": "walk", "facing": AT_DOOR[2], "then": list(then)}
    # lying in the bunk (he wakes there): he gets up first, frame by frame, then walks
    return [IF([{"type": "is_hiding"}], [bunk_moves(BED_UP, then=[dict(STOP_HIDING), DELAY(STAND_HOLD, [copy.deepcopy(walk)])])], [walk])]
TO_YARD = [SF("went_out", "true"), HIDE("tray"), HIDE("shoes_face"), *MORNING_OVER, *walk_out([ARRIVE("yard", IN_YARD, **DOOR)])]

def walk_back(label, deeds, back):
    """A guard's "Done?" answered: he says `label` where he stands (the yard, the showers, the hall), and only once his
    line is said does the cell come up, with `back` (the arrival, the walk-back words, BACK_IN) said there. The
    transitions audit (Dec 18 2026): as one talk the room change ran in its first beat, so the cell came up under his
    "Done. Take me back in." with Gus drawn where his walk-in would end, then popped to the door when the next line's
    timer fired and walked in from there. A room change in a later beat starts its walk-in at once, from the door.
    `deeds` (state) still run at once, so nothing is lost if the moment is cut short; the beats follow him (in_view
    False) and his line holds the input, so the cell always comes."""
    quoted = '"' + label + '"'
    return kit.CH(label, [SEQ(BEAT_(M(quoted, speaker="Gus", lock_input=True), *deeds),
                               BEAT_(*back, after_voice=True, wait=0.3), in_view=False)])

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
        if ch["then"] and ch["then"][0].get("type") == "play_pose":
            continue   # a death shown at the glass (CAUGHT): his face stays in it under the card
        ch["then"] = [HIDE(face)] + ch["then"]
    return [HIDE("shoes_face"), SHOW(face), DLG(prompt, choices, speaker=WINDOW_FACES[face])]

def kroll_at_window():
    """Kroll's day face fills the window for a few seconds (shower days, when he works the door)."""
    return [HIDE("shoes_face"), SHOW("kroll_day_face"), DELAY(4, [HIDE("kroll_day_face")])]

def bribe(lines, paid_with):
    """Gus at the slot, Dunleavy at the window for five seconds, then the deal."""
    # walked to the pose's own spot first (Dec 24 2026): the tray's walk_to is now its reach spot, 85 units from the
    # slot pose, so paid at the tray he jumped to the slot; from the door's spot it is a step
    return [{"type": "traverse", "from_here": True, "path": [list(PAY_SPOT[:2])], "sprite_set": "walk", "facing": "right",
             # his face stays at the glass until the last line is said (polish round 2: a 5 s delay took it away
             # while his own "I smoke slow" still played)
             "then": one_hero_pose("gus_slot", 3) + [HIDE("shoes_face"), SHOW("dunleavy_face"),
                     SEQ(BEAT_(lines[0], REM(paid_with), SF("bribed"), SCORE("bribe", 3)),
                         *[BEAT_(l, after_voice=True) for l in lines[1:]],
                         BEAT_(HIDE("dunleavy_face"), after_voice=True, wait=0.4), in_view=False)]}]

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
    """Crouched at the door gap for both lines; the reply is in his hands once the second is said (held_pose)."""
    return held_pose("gus_crouch",
                     M("I tie the order kite to the line, slide it under the door and give it a long flick toward D-13. Three tugs: got it.", sfx="slot_clank"),
                     M("Five minutes later the line comes back with an answer: a strip of paper, all numbers. Preacher's reply. It starts 1:3:7."),
                     now=[REM("order_kite"), SF("order_sent")], late=[ADD("reply_kite")])

# ── the spork folds double on any hard edge in the cell ──
def bend_spork(line, facing="right", set_="take", spot=None):
    """The spork folded on a hard edge, said in that edge's own words (the round 12 skeptic: one sentence on every
    object read machine-made; the bunk's line names the fold in full). Shown (panel polish round 1: told, he stood
    idle): his hands on the edge (a take set where he stands, facing it, or at `spot`), the fold on the reach's
    closed frame with a crack, then his line."""
    deed = (REM("spork"), ADD("bent_spork"))
    if set_ == "take":   # side-on, his mouth drawn: the line said while he levers it (polish round 3), the spork in his
        # hand across the edge, then up out of his fist folded (take_spork, build_deeds.py: polish round 4)
        return I("use_item", TAKE_SAID(line, "take_spork", facing, *deed, sound="combine", spot=spot), item="spork")
    if spot:
        return I("use_item", [REACH(spot, set_, *deed, sound="combine", then=[M(line)])], item="spork")
    return I("use_item", [TAKE(set_, facing, *deed, sound="combine", then=[M(line)])], item="spork")

# ── into the wall: the crawl, the empty-bunk warning, then the death ──
def enter_chase():
    return IF([F("chase_lit")], [VIEW("chase")], [VIEW("chase_dark")])

def crawl_in():
    return [M("I look back at the bunk. The dummy's breathing. Well, it isn't, but it looks it. I get down on my belly and crawl into the dark."),
            *one_hero_pose("gus_crawl", 2.2, [enter_chase()])]

COUNT_OFF = DIE("Count Off", "You crawled into the wall and left an empty bunk behind you. The 2 a.m. count found it in four seconds, and the sirens found you in four minutes. Leave someone in bed: someone with soap for a face and hair from the drain.")
def count_off():
    """Shown (round 21): he crawls in (the gus_crawl pose, held in the hole), Kroll's keys and his face at the window,
    the torch walking up the empty bunk, then the siren."""
    # the crawl is his hiding pose (as kroll_torch kneels him by the bowl), so it stays in the hole under the card;
    # the idle steps only time the beats (he isn't drawn while he hides)
    return [{"type": "start_hiding", "object": "gus_crawl"}, SHOW("gus_crawl"),
            CAUGHT(COUNT_OFF,
                   STEP_(2.2),
                   # round 25: the camera pushes in on the window as Kroll's face comes to it (a slit otherwise), then
                   # back out as his torch walks up the empty bunk
                   # round 26: his face at the food slot, not the window's 5-pixel slit (kroll_slot, build_reactions.py)
                   STEP_(1.2, SOUND("slot_clank"), SHOW("kroll_slot"), zoom_on(DOOR_SLOT, SLOT_ZOOM, 0.6), sound="kroll_round"),
                   STEP_(2.6, zoom_on(CENTRE, 1, 0.6), HIDE("kroll_slot"), *torch_walks(TORCH_IN, 2.2)),
                   STEP_(1.8, CUE("red_pulse"), sound="siren_distant"))]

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

# where he stands under the caged ceiling light (ceiling_light, 444-520 wide): his raised hand (gus_reach_up's arm, 27
# game px right of his middle) straight below its middle, a step forward of the wall (round 27: at (482, 562) he stood
# against the back wall with the grille framed between his legs, the hand a hand's width right of the cage)
# Round 30 (the independent panel's round 29): a step back to the floor's back edge (y 556, the floor's top at 547), so
# the spork in his fist (gus_reach_up/gus_reach_jab) is under the cage's foot and the death's hop reaches it; the
# spork's x is 29 game px right of his middle, so he stands 58 left of the cage's middle (482)
UNDER_CAGE = (424, 556, "up")


def wet_fingers_warning(spork):
    # shown (the independent panel's round 25): his hand up toward the cage first, then the line turned to us. Round
    # 26: he reached from wherever he stood; now he walks under the cage and goes up on his toes, the hand up at it
    # (gus_reach_up, build_reactions.py), then the line
    return I("use_item", [{"type": "traverse", "from_here": True, "path": [list(UNDER_CAGE[:2])], "sprite_set": "walk",
                           "facing": "up", "then": [
                               {"type": "play_pose", "facing": "up", "steps": [{"sprite_set": "reach_up", "seconds": 1.6, "effects": [SF("light_warned")], "at_frame": 1}],
                                "then": [M("I reach up toward the cage and my wet fingers tingle before I even touch it. Every hair on my arm stands up. ...No. Not that.")]}]}],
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
NEAR_MISS_AT = (560, 628)   # where he crouches in the bowl's shadow for it, left of the bowl under the sink, facing it (art.py gus_crouch_dark; round 31: (712, 628) right of it put his boots in the door's light strip; round 29 (566, 640) on the lit floor)
NEAR_MISS_TORCH_S = 6.5   # the near miss's torch, door to the dummy's hair, over most of the line that walks it there (3.2 until round 29)
def kroll_torch():
    return [IF([INV("cell_night"), ST("vent_grille", "half")], [IF([ST("bunk", "dummy")], [SEQ(
        BEAT_(SOUND("kroll_round"), SHOW("kroll_face"), SHOW("torch_spot"), MOVE_OBJ("torch_spot", TORCH_IN, NEAR_MISS_TORCH_S),
              # round 29: low and dark in the bowl's shadow (art.py gus_crouch_dark), the torch walked slow enough to be
              # seen crossing the floor and the bunk as the line says it (round 20: the pose shown, not only named)
              {"type": "start_hiding", "object": "gus_crouch_dark", "at": {"x": NEAR_MISS_AT[0], "y": NEAR_MISS_AT[1], "facing": "right"}},
              SHOW("gus_crouch_dark"),
              M("Keys. Boots. I flatten myself into the dark beside the bowl. The torch hits the window and walks across the bunk... across the hair from the drain... and stops.", lock_input=True)),
        BEAT_(M(SLEEP_TIGHT, sfx="kroll_round", lock_input=True, speaker="Kroll"),
              after_voice=True, wait=0.5),
        BEAT_(HIDE("kroll_face"), MOVE_OBJ("torch_spot", TORCH_OUT, 0.9, hide_at_end=True, fade_out=0.6),
              M("I breathe for the first time in a minute. Flush. Saw."), after_voice=True, wait=0.5),
        BEAT_(HIDE("gus_crouch_dark"), dict(STOP_HIDING), after_voice=True, wait=0.3), in_view=False)],
        [SOUND("kroll_round"), M("Keys, far down the tier. The count's coming round, and my bunk is empty. Somebody had better be in it when he gets here.")])])]

# ── a death shown before its card ──
# The panel's round 21: nine of the eleven deaths cut from words straight to the card. Each now plays its catch first,
# from art and sounds the game already has (no new pictures): a play_pose on Gus where he stands (his idle set, or a
# pose object step), one step per beat with its sound and its staging, and the card in the pose's `then`. A pose cut
# short by a click still runs every step's effects and `then`, so the death can't be skipped, only hurried; the
# soft-lock search runs it all at once, so the proof sees the same death. The validator's `death staging` lint
# (--showcase) checks every card has something shown or played before it.
def torch_walks(path, seconds):
    """Kroll's torch pool (torch_spot, the night count's own) set down at the start of `path` and walked along the rest
    (it may still be wherever the last round left it)."""
    return [MOVE_OBJ("torch_spot", path[:1], 0), SHOW("torch_spot"), MOVE_OBJ("torch_spot", path[1:], seconds)]

# ═════════════════════════════════════════════════════════════════════════
# 2. THE ROOMS
# ═════════════════════════════════════════════════════════════════════════
def view(id, name, floor, start, objs, hints, bg=None, facing="down", depth_scale=None, on_enter=None, particles=None):
    walk = {"floor": floor}
    if depth_scale:
        walk["depth_scale"] = depth_scale
    bg = bg or id
    v = {"id": id, "walk_area": walk, "character": {"x": start[0], "y": start[1], "facing": facing, "sprite_set": "idle"},
         "name": name, "background_key": bg, "background_file": f"backgrounds/{bg}.webp", "objects": objs}
    if on_enter:
        v["on_enter"] = on_enter
    if particles:
        v["particles"] = particles
    v["hints"] = hints
    return v
V = {}

# Floors are open floor only (CLAUDE.md rule 16). They come from the painted floor masks (scripts/build_floors.py ->
# scripts/floors.json, put on the views after they are built, below); a view is made with no floor of its own.
